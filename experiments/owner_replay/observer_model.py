"""Load the six fixed observer readers and qualify the existing Rust GRU ABI."""
from collections import Counter
import ctypes as c
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from math import fsum, sqrt
import re

import torch
from torch.nn.functional import normalize

from experiments.owner_choice import learn, native
from . import commitment, observer_fit as fit, scope_native


PIN = "8ba6a46d032d356ddaa6e80380493879ab64af04a6141573d59c91b4c006eef7"
DIRECTORY = fit.ROOT/"observer-readers"
ROSTER = {f"{arm}-{seed}" for arm in learn.ARMS for seed in learn.SEEDS}


def load(directory=DIRECTORY):
    examples = list(fit.examples())
    return load_files(directory, "observer_fit.json", PIN, examples, fit.vocabulary(examples),
                      ROSTER, fit.ROLES, fit.ACTS)


def load_files(directory, ledger, pin, examples, vocab, roster, roles, acts):
    raw = (fit.ROOT/ledger).read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != pin:
        raise ValueError("Changed training ledger")
    data = json.loads(raw)
    if (data["source"] != fit.fingerprint(examples) or data["weights"].keys() != roster
            or {p.name for p in directory.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Wrong training source or checkpoint roster")
    models = {}
    for key, receipt in data["weights"].items():
        path = directory/(key+".pt")
        if (path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1
                or path.stat().st_size != receipt["bytes"]):
            raise ValueError("Unexpected file")
        payload = path.read_bytes()
        if sha256(payload).hexdigest() != receipt["sha256"]:
            raise ValueError("Changed observer file")
        d = torch.load(BytesIO(payload), weights_only=True, map_location="cpu")
        state = d.pop("state")
        arm, seed = key.split("-")
        if d != dict(source=data["source"], vocab=vocab, roles=roles, acts=acts,
                     seed=int(seed), arm=arm):
            raise ValueError("Unexpected training metadata")
        model = learn.Reader(vocab, arm)
        model.load_state_dict(state)
        if any(not p.isfinite().all() for p in model.parameters()):
            raise ValueError("Non-finite parameters")
        models[key] = model.eval().requires_grad_(False)
    return models


def approval():
    if native.stamp().read_bytes() != native.receipt():
        raise ValueError("Requalify the native sentence reader")


def qualified(directory=DIRECTORY):
    approval()
    return qualify_files(load(directory))


def _weight_bytes(model):
    return b"".join(p.numpy().tobytes() for p in model.parameters())


def qualify_files(models, *, _checks=None):
    approval()
    call = c.CDLL(str(native.BINARY.resolve(strict=True))).corollary_choice_v1
    call.argtypes = [c.POINTER(native.Weights), c.POINTER(native.Sentence)]
    call.restype = native.Scores
    approval()
    result = {}
    for key, model in models.items():
        payload = _weight_bytes(model)
        if len(payload) != c.sizeof(native.Weights):
            raise ValueError("Observer shape does not fit native ABI")
        reader = scope_native._Scope(model, native.Weights.from_buffer_copy(payload), call)
        capture = None if _checks is None else _checks[key].capture
        reader.qualification = scope_native.compare(reader, scope_native.probes(), _capture=capture)
        if reader.calls <= reader.fallbacks:
            raise ValueError("No successful native calls")
        reader.calls = reader.fallbacks = 0
        result[key] = reader
    approval()
    return result


def majority(values):
    counts = Counter(values)
    return next((k for k, n in counts.items() if 2*n > len(values)), None)


@dataclass(frozen=True)
class Reading:
    act: str | None
    # One-based token positions. Zero is no named referent, None is a split vote.
    owner: int | None
    observer: int | None
    listener: int | None
    box: int | None

    def resolve(self, tokens, role):
        pos = getattr(self, role)
        if pos and tokens[pos-1].isalpha():
            return tokens[pos-1].casefold()
        return None


class Panel:
    def __init__(self, models, *, acts=fit.ACTS, reading=Reading):
        if not models or len(models) != len(set(map(id, models))):
            raise ValueError("Expected distinct voters")
        self.models = tuple(models)
        self.acts, self.reading = acts, reading
        first = self.models[0]
        self.vocab, self.arm = first.vocab, first.arm
        if any(m.vocab != self.vocab or m.arm != self.arm for m in self.models):
            raise ValueError("Incompatible vocabularies")

    @torch.inference_mode()
    def __call__(self, tokens):
        if not 0 < len(tokens) < learn.WIDTH:
            return self.reading(*(None,)*5)
        encoded = tuple(torch.tensor([v]) for v in learn.encode(tokens, self.vocab, self.arm))
        votes = []
        for m in self.models:
            scores, pointers = m(*encoded)
            if not scores.isfinite().all() or not pointers.isfinite().all():
                return self.reading(*(None,)*5)
            votes.append((self.acts[scores[0].argmax().item()], *pointers[0].argmax(0).tolist()))
        return self.reading(*(majority(column) for column in zip(*votes, strict=True)))


def features(tokens):
    return commitment.terms(["[MASK]" if t.isdecimal() else t.casefold() for t in tokens])


def _sparse_matrix(rows, vocab):
    """Each Counter has already summed repeated words and bigrams at a unique address."""
    columns = {term: i for i, term in enumerate(vocab)}
    width = len(vocab)
    x = torch.zeros((len(rows), width), dtype=torch.float64)
    offsets, values = [], []
    for i, counts in enumerate(rows):
        for term, count in counts.items():
            if count:
                offsets.append(i * width + columns[term])
                values.append(count)
    if offsets:
        x.view(-1).scatter_(0, torch.tensor(offsets, dtype=torch.long), torch.tensor(values, dtype=x.dtype))
    return normalize(x, dim=1)


class Sparse:
    """External word and bigram statistics, fit once. No names or counts as labels."""
    kinds = ("now", "limit", "ask_now", "ask_limit", "other")
    acts = ("assert", "unconfirmed", "edit")

    def __init__(self, *, _matrix=_sparse_matrix):
        rows = list(fit.examples())
        # Remove variable content in the frames, keep numerical position.
        texts = [re.sub(r"\{\w+\}", "", row.text.replace("{n}", "0")) for row in rows]
        features_by_row = [features(learn.tokenize(t)) for t in texts]
        self.frequency = Counter(t for counts in features_by_row for t in counts)
        vocab = sorted(self.frequency)
        x = _matrix(features_by_row, vocab)

        def ridge(labels, classes):
            valid = [i for i, v in enumerate(labels) if v is not None]
            matrix = x[valid]
            y = torch.eye(len(classes), dtype=x.dtype)[[classes.index(labels[i]) for i in valid]]
            gram = matrix @ matrix.T
            gram.diagonal().add_(.1)
            return matrix.T @ torch.linalg.solve(gram, y)

        prop = ridge([row.kind for row in rows], self.kinds)
        acts = [None if r.act == fit.IGNORE else "assert" if r.act == 0 else
                "edit" if r.act == 4 else "unconfirmed" for r in rows]
        self.w = dict(zip(vocab, torch.cat((prop, ridge(acts, self.acts)), dim=1).tolist(), strict=True))

    def scores(self, tokens):
        known = [(n, self.w[t]) for t, n in features(tokens).items() if t in self.w]
        norm = sqrt(sum(n*n for n, _ in known))
        if not norm:
            return None, None
        values = [fsum(n*w[j] for n, w in known)/norm for j in range(8)]
        kind = max(range(5), key=values.__getitem__)
        act = max(range(5, 8), key=values.__getitem__)
        # The exact digit gate separates a property mention from a request.
        if any(t.isdecimal() for t in tokens) and kind != 4:
            kind = int(values[1]+values[3] > values[0]+values[2])
        return self.kinds[kind], self.acts[act-5]
