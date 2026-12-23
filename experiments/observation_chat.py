"""Compare frozen two-mention readers at the ordinary offline Chat fallback."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from types import MappingProxyType

import torch

import event_chat as chat
import observation_fit as fit
import quantity_literals
from operation_program import Python, Rust
import role_kernel


ROOT = Path(__file__).resolve().parent/"results"
LEGACY = "b31f106fe37e4458224d0bf4256bc38d8e80e7687a02cce4baf052f3769ee4aa"
PIN = "99c30baed6b94fdcbcc14bd3429509e0b44e777082f4464ff21cb0cc6582e155"
SEPARATE = tuple(f"linked-{i}" for i in fit.SEEDS)
ARMS = ("sum", "overlap", "retain", "linked", "unlinked", "inventory", "typed", *SEPARATE)


def panels(directory=None, *, legacy=False):
    if directory is None:
        directory = ROOT/("observations" if legacy else "observations-controlled")
    receipt = "observation_fit.json" if legacy else "observation_corrected.json"
    text = (ROOT/receipt).read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != (LEGACY if legacy else PIN):
        raise ValueError("Changed fit receipt")
    records = json.loads(text)["weights"]
    keys = {f"{arm}-{i}" for arm in fit.ARMS for i in fit.SEEDS}
    if (set(records) != keys or directory.is_symlink()
            or {f.name for f in directory.iterdir()} != {k+".pt" for k in keys}):
        raise ValueError("Unexpected observation roster")
    result = {}
    vocab = None
    for arm in fit.ARMS:
        models = []
        for seed in fit.SEEDS:
            key = f"{arm}-{seed}"
            path = directory/(key+".pt")
            if not path.is_file() or path.is_symlink() or path.stat().st_nlink != 1:
                raise ValueError("Expected one regular file")
            data, record = path.read_bytes(), records[key]
            if len(data) != record["bytes"] or sha256(data).hexdigest() != record["sha256"]:
                raise ValueError("Changed observation checkpoint")
            saved = torch.load(BytesIO(data), weights_only=True, map_location="cpu")
            if ((saved["format"], saved["arm"], saved["seed"]) != (fit.FORMAT, arm, seed)
                    or (vocab and saved["vocab"] != vocab)):
                raise ValueError("Incompatible checkpoint")
            vocab = saved["vocab"]
            model = fit.Reader(vocab)
            model.load_state_dict(saved["state"])
            if sum(p.numel() for p in model.parameters()) != record["parameters"]:
                raise ValueError("Wrong model size")
            models.append(model.eval().requires_grad_(False))
        result[arm] = tuple(models)
    return result


@dataclass(frozen=True)
class Method:
    name: str
    base: object
    forms: dict
    models: tuple
    engine: object
    align: object


def methods(arms, *, legacy=False):
    """Compare typed and native arithmetic on otherwise identical linked readers."""
    fits = panels(legacy=legacy)
    original = arms["frozen"].base
    typed = replace(original, arithmetic=role_kernel.specialize(original.arithmetic))
    fast = replace(original, arithmetic=role_kernel.specialize(
        original.arithmetic, chat.typed.expression_engine.BINARY))
    rust = Rust()
    forms = MappingProxyType(dict(arms["joint"].forms))
    result = {}
    for name in ARMS:
        panel = fits["unlinked" if name == "unlinked" else "linked"]
        if name in SEPARATE:
            panel = (panel[SEPARATE.index(name)],)
        reference = name == "typed"
        mode = "alphabetic" if legacy and name == "overlap" else name
        result[name] = Method(mode, typed if reference else fast, forms,
                              panel, Python if reference else rust,
                              None if name == "unlinked" else fit.links.python)
    return result


def observations(history, query):
    """Yield most recent first. An index is a distance in user turns."""
    question = fit.tokens(query)
    if not question:
        return
    for distance, raw in enumerate(reversed(history), 1):
        terms = fit.tokens(raw)
        if not terms or len(terms+question) > fit.WIDTH:
            continue
        text = quantity_literals.parse(raw)
        if text and len(text.values) == 2 and sum(w.isdigit() for w in terms) == 2:
            yield distance, raw, terms, text.values


@torch.inference_mode()
def decide(method, candidates, query):
    features = [fit.features(terms+query, len(terms), method.models[0].vocab,
                             method.forms, method.align) for _, _, terms, _ in candidates]
    batch = fit.batch(features)
    scores = torch.stack([m(*batch) for m in method.models])
    support = scores[:, :, :2].softmax(2).mean(0)[:, 1]
    programs = scores[:, :, 2:].softmax(2).mean(0)
    if not scores.isfinite().all():
        return None
    for j, p in enumerate(support.tolist()):
        if p > .5:
            best, = torch.where(programs[j] == programs[j].max())
            if best.numel() != 1:
                return None
            return candidates[j], fit.PROGRAMS[best.item()]
    return None


class Attempt(chat.typed.Attempt):
    def __init__(self, method):
        self.method = method
        self.history = ()
        super().__init__(method.base)

    def resolve(self, raw, candidates):
        query = fit.tokens(raw)
        if self.method.name in ("overlap", "alphabetic"):
            old = self.method.name == "alphabetic"
            question = {w.lower() for w in query if not old or w.isalpha()}

            def rank(row):
                return len(question.intersection(w.lower() for w in row[2]))

            best = max(candidates, key=rank)
            if old and not rank(best):
                return None
            proposal = self.policy.arithmetic(best[1]+" "+raw)
            if not proposal or any(i >= 2 for i in proposal.slots):
                return None
            return best, next(p for p in fit.PROGRAMS if p.op.name.lower() == proposal.op
                              and (p.left, p.right) == proposal.slots)
        if self.method.name == "sum":
            return candidates[0], fit.PROGRAMS[0]
        return decide(self.method, candidates, query)

    def reply(self, raw):
        if self.method.name == "retain":
            self.previous = self.history[-1] if self.history else None
            return super().reply(raw)
        candidates = list(observations(self.history, raw))
        if not candidates:
            return super().reply(raw)
        if self.method.name == "inventory" and self.previous:
            reply = super().reply(raw)
            if reply and self.trace["kind"] == "count":
                return reply
            self.trace = self.unanswered = None
        choice = self.resolve(raw, candidates)
        if choice:
            (distance, scene, _, values), program = choice
            value = program.execute(values, self.method.engine)
            if value is not None and value >= 0:
                i, j = program.left, program.right
                self.trace = dict(source=scene, distance=distance, prior=True, people=[],
                                  kind="program", op=program.op.name.lower(), slots=(i, j), total=value)
                return str(value), (f'I used your earlier message “{scene}” and assumed you meant '
                                    f'{values[i]} {"+-*/"[program.op]} {values[j]} = {value}. '
                                    'I may have misunderstood the connection.')
        self.previous = None
        return super().reply(raw)


class Trial(chat.typed.source.Trial):
    def __init__(self, method):
        chat.typed.source.Chat.__init__(self, candidate=Attempt(method))

    def reply(self, text):
        self.candidate.history = tuple(user for user, _ in self.recent[-4:])
        try:
            return super().reply(text)
        finally:
            self.candidate.history = ()


def factory(candidate=None):
    if candidate is None or isinstance(candidate, chat.Method):
        return chat.factory(candidate)
    return Trial(candidate)
