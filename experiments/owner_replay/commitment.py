"""Train one-line commitment readouts on the two opened cohorts only.

Inputs are the two changed statements. Group IDs, question, expected amount
and property stay outside the feature extractor. See COMMITMENT.md.
"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
import re
from time import perf_counter

import torch
from torch.nn.functional import normalize

from experiments.owner_choice import plain
from experiments import role_vectors
from . import endorsement_trial as trial

OPENED = ("endorsement", "balanced")
MODES = ("words", "pooled", "token")
ARMS = ("ordinary", "difference", "scrambled")
RIDGE = .1
FORMAT = "one-line-1"


def mask(text):
    words = re.findall(r"[^\W\d_]+|\d+|[^\w\s]", text.casefold().replace("’", "'"))
    slots = [i for i, w in enumerate(words) if w.isdecimal()]
    if len(slots) != 1 or len(words) > 64:
        return None
    words[slots[0]] = "[MASK]"
    return words, slots


def pairs(source):
    if source not in OPENED:
        raise ValueError("Only opened training sources")
    result = []
    for row, key in zip(trial.stories(source), trial.keys(source), strict=True):
        side = trial.direct_side(row, key)
        lines = [h[row["index"]] for h in trial.histories(row)]
        result.append((lines[side], lines[1-side]))
    return result


def terms(tokens):
    return Counter([*tokens, *(a+" "+b for a, b in zip(tokens, tokens[1:]))])


def lexical(samples, vocab):
    rows = [terms(tokens) for tokens, _ in samples]
    return normalize(torch.tensor([[counts[t] for t in vocab] for counts in rows],
                                  dtype=torch.float64), dim=1)


def features(rows, mode):
    if mode == "pooled":
        return torch.stack([row[0] for row in rows]).double()
    if mode == "token":
        return normalize(torch.stack(rows).flatten(1).double(), dim=1)
    raise ValueError("Unknown encoder mode")


def coefficients(x, arm):
    if arm not in ARMS or len(x) % 2 or len(x) == 0:
        raise ValueError("Expected paired rows")
    # Each pair is direct, then unconfirmed. No intercept fitted to length.
    mean = x.mean(dim=0)
    if arm == "ordinary":
        design = x-mean
        y = x.new_tensor([1., -1.]*(len(x)//2))
    else:
        design = x[::2]-x[1::2]
        signs = [1.] * len(design)
        if arm == "scrambled":
            for i in Random(911).sample(range(len(signs)), len(signs)//2):
                signs[i] = -1.
        y = x.new_tensor(signs)
    gram = design @ design.T
    gram.diagonal().add_(RIDGE)
    weights = design.T @ torch.linalg.solve(gram, y)
    return weights, -(mean @ weights)


def matrices(records, encoder):
    samples = [mask(text) for pair in records for text in pair]
    if any(s is None for s in samples):
        raise ValueError("Unsupported training line")
    vocab = sorted({t for row, _ in samples for t in terms(row)})
    rows = [item for i in range(0, len(samples), 16)
            for item in encoder(samples[i:i+16])]
    return vocab, {"words": lexical(samples, vocab),
                   "pooled": features(rows, "pooled"), "token": features(rows, "token")}


def fit(directory, encoder):
    directory.mkdir(exist_ok=False, parents=True)
    ledger = {}
    for sources in ((OPENED[0],), (OPENED[1],), OPENED):
        name = "both" if sources == OPENED else sources[0]
        records = [pair for source in sources for pair in pairs(source)]
        vocab, data = matrices(records, encoder)
        for mode, x in data.items():
            for arm in ARMS:
                key = "-".join((name, mode, arm))
                w, b = coefficients(x, arm)
                if not w.isfinite().all() or not b.isfinite():
                    raise ValueError("Invalid parameters")
                payload = dict(key=key, version=FORMAT, vocab=vocab if mode == "words" else [],
                               source={s: trial.PINS[s] for s in sources}, ridge=RIDGE,
                               w=w, b=b, encoder=None if mode == "words" else encoder.info)
                path = directory/(key+".pt")
                with path.open("xb") as stream:
                    torch.save(payload, stream)
                ledger[key] = dict(bytes=path.stat().st_size, parameters=w.numel()+1,
                                   sha256=sha256(path.read_bytes()).hexdigest())
    return ledger


class Predictor:
    def __init__(self, raw, key, receipt, encoder):
        if len(raw) != receipt["bytes"] or sha256(raw).hexdigest() != receipt["sha256"]:
            raise ValueError("Wrong checkpoint")
        data = torch.load(BytesIO(raw), weights_only=True, map_location="cpu")
        origin, self.mode, arm = key.split("-")
        sources = OPENED if origin == "both" else (origin,)
        self.w, self.b, self.vocab = data.pop("w"), data.pop("b"), data.pop("vocab")
        self.encoder = encoder if self.mode != "words" else None
        if (self.mode not in MODES or arm not in ARMS or not set(sources) <= set(OPENED)
                or data != dict(key=key, version=FORMAT, source={s: trial.PINS[s] for s in sources},
                                ridge=RIDGE, encoder=self.encoder.info if self.encoder else None)):
            raise ValueError("Unexpected training sources")
        width = dict(words=len(self.vocab), pooled=384, token=768)[self.mode]
        if (bool(self.vocab) != (self.mode == "words") or self.vocab != sorted(set(self.vocab))
                or self.w.shape != (width,) or self.b.ndim or receipt["parameters"] != width+1
                or not all(v.dtype == torch.float64 and v.isfinite().all() for v in (self.w, self.b))):
            raise ValueError("Invalid model")

    @torch.inference_mode()
    def __call__(self, text):
        sample = mask(text)
        if sample is None:
            return None
        x = (lexical([sample], self.vocab) if self.mode == "words"
             else features(self.encoder([sample]), self.mode))
        score = x[0] @ self.w + self.b
        return bool(score > 0) if score.isfinite() else None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        start = perf_counter()
        encoder = role_vectors.Encoder()
        loaded = perf_counter()
        trained = fit(args.directory, encoder)
        print(json.dumps(dict(weights=trained, encoder=encoder.info, torch=str(torch.__version__),
                              load_s=round(loaded-start, 5), fit_s=round(perf_counter()-loaded, 5)),
                         sort_keys=True, indent=2))
