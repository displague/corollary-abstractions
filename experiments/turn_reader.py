"""Research replacement at the same offline Chat memory calculation boundary."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from time import perf_counter_ns

import torch

import inquiry_capture as trial
from inquiry_capture import chat
import inquiry_boundary
import turn_bounds
import turn_fit as fit
import turn_native as native


ROOT = chat.study.ROOT
PIN = "ffc367e3b5f6e948f9a3ea481e4bd17281bdc2350147ca70ba8f0fe84a157eb0"
SINGLES = tuple(f"full-{seed}" for seed in fit.SEEDS)


def load(directory=ROOT/"turn-programs"):
    return load_panels(directory, ROOT/"turn_fit.json", PIN, fit)


def load_panels(directory, path, pin, training):
    receipt = path.read_text(encoding="utf8")
    if sha256(receipt.encode()).hexdigest() != pin:
        raise ValueError("Changed program receipt")
    report = json.loads(receipt)
    weights = report["weights"]
    roster = {f"{arm}-{seed}" for arm in training.ARMS for seed in training.SEEDS}
    if (set(weights) != roster or directory.is_symlink()
            or {f.name for f in directory.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Unrecognized program roster")
    panels = {}
    for arm in training.ARMS:
        models = []
        for seed in training.SEEDS:
            key = f"{arm}-{seed}"
            path = directory/(key+".pt")
            if not path.is_file() or path.is_symlink() or path.stat().st_nlink != 1:
                raise ValueError("Expected a single regular file")
            raw = path.read_bytes()
            if len(raw) != weights[key]["bytes"] or sha256(raw).hexdigest() != weights[key]["sha256"]:
                raise ValueError("Different weights")
            row = torch.load(BytesIO(raw), weights_only=True, map_location="cpu")
            vocab = row["vocab"]
            if ((row["format"], row["arm"], row["seed"]) != (training.FORMAT, arm, seed)
                    or fit.digest(vocab) != report["vocabulary"]):
                raise ValueError("Different reader or vocabulary")
            model = fit.base.Reader(fit.table(vocab))
            model.load_state_dict(row["state"])
            if sum(p.numel() for p in model.parameters()) != weights[key]["parameters"]:
                raise ValueError("Different parameter count")
            models.append(model.eval().requires_grad_(False))
        panels[arm] = tuple(models)
    return vocab, panels


def decision(scores, single=None):
    """Select by text alone. Reject missing evidence and ties before execution."""
    x = torch.tensor(scores, dtype=torch.float32, device="cpu")
    if x.shape != (3, 8) or not x.isfinite().all():
        raise ValueError("Invalid program panel")
    if single is not None:
        if type(single) is not int or not 0 <= single < 3:
            raise ValueError("Unknown voter")
        x = x[single:single+1]
    gate, programs = (head.softmax(1).mean(0) for head in x.split((2, 6), dim=1))
    best, = torch.where(programs == programs.max())
    return bool(gate[1] > .5), best.item() if len(best) == 1 else None


@dataclass(frozen=True)
class Policy(chat.Policy):
    arm: str = ""
    vocab: object = None
    infer: object = None
    single: int | None = None


class Attempt(chat.Attempt):
    def resolve(self, raw, candidates):
        request = fit.base.tokens(raw)
        source = chat.choose(candidates, request)
        distance, _, words, values = source
        policy = self.condition
        allowed = policy.permit(words, request)
        if type(allowed) is not bool:
            raise ValueError("Invalid admission")
        step = self.decision = dict(distance=distance, allowed=allowed, stage="rejected")
        if not allowed:
            return None
        projected = chat.projection(policy, raw, values)
        if projected is None:
            step["stage"] = "excluded amount"
            return None
        step["stage"] = "no program"
        question = fit.base.tokens(projected)
        if not question:
            return None
        features = fit.encode(words, question, policy.vocab, policy.original.forms, policy.arm)
        present, choice = decision(policy.infer(*features), policy.single)
        step.update(present=present, choice=choice)
        if not present or choice is None:
            return None
        plan = fit.base.PROGRAMS[choice]
        # The inherited reply path performs the checked, nonnegative execution.
        step["stage"] = "program"
        return source, plan


class Trial(chat.Trial):
    def __init__(self, policy):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy))


def factory(policy=None):
    if isinstance(policy, Policy):
        return Trial(policy)
    if isinstance(policy, chat.Policy):
        if policy.name == "turn":
            return inquiry_boundary.Trial(policy, policy.name)
        if policy.name in ("source", "add"):
            return turn_bounds.Trial(policy, policy.name)
    return chat.factory(policy)


def compose():
    models, setup = trial.previous.methods()
    old, times = trial.reader.compose(models)
    policy = old["ordered"]
    start = perf_counter_ns()
    vocab, panels = load()
    loaded = perf_counter_ns()
    dll = chat.study.chat.typed.expression_engine.BINARY
    methods = {arm: Policy(arm, policy.original, policy.permit, arm=arm, vocab=vocab,
                           infer=native.qualify(models, dll)) for arm, models in panels.items()}
    full = methods["full"]
    methods["typed"] = replace(full, name="typed", infer=native.typed(panels["full"]))
    methods["guarded"] = replace(full, name="guarded", reject_new=True, hide_echo=True)
    for i, name in enumerate(SINGLES):
        methods[name] = replace(full, name=name, single=i)
    for name in ("turn", "source", "add"):
        methods[name] = replace(policy, name=name)
    methods.update(inferred=policy, frozen=old["frozen"], overlap=old["overlap"])
    return methods, dict(**setup, **times, programs_ms=(loaded-start)/1e6,
                         program_setup_ms=(perf_counter_ns()-loaded)/1e6)
