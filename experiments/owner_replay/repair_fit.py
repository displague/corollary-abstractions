"""Transfer a frozen decision about revising a word problem. See REPAIRS.md."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from time import perf_counter

import torch

from experiments.owner_choice import plain
from . import commitment as c

ROOT = Path(__file__).resolve().parents[1]/"results"
TRAIN = {"quantity_dialogues": "138cf748b66fb028831ada88f0602cd992442b755a5b294a6627bd39303e86e3",
         "quantity_round2": "ea96641026218f1dcad52f21bea30e3e98ce1662f90d281d5b40e94aa589ea85"}


def samples():
    files = {}
    for name, pin in TRAIN.items():
        raw = (ROOT/(name+".json")).read_text(encoding="utf8")
        if sha256(raw.encode()).hexdigest() != pin:
            raise ValueError("Changed source")
        files[name] = json.loads(raw)
    prior = files["quantity_dialogues"]
    for group in (prior["chains"], prior["contrasts"], prior["rates"], files["quantity_round2"]):
        for chain in group:
            for row in chain:
                if row["kind"] not in ("edit", "new"):
                    raise ValueError("Unknown training target")
                yield row["text"], row["kind"] == "edit"
    for text in prior["unrelated"]:
        yield text, False


def mask(text):
    tokens = re.findall(r"[^\W\d_]+|\d+|[^\w\s]", text.casefold().replace("’", "'"))
    positions = [i for i, t in enumerate(tokens) if t.isdecimal()]
    for i in positions:
        tokens[i] = "[MASK]"
    return tokens, positions


def coefficients(x, y):
    if len(x) != len(y) or not (y > 0).any() or not (y < 0).any():
        raise ValueError("Need both classes")
    # Each class carries half the mass. Keep average row weight at one.
    ratios = torch.stack([(y == target).sum() for target in y])
    weight = len(x)/(2*ratios.double())
    mean = weight @ x / len(x)
    design = (x-mean) * weight.sqrt()[:, None]
    gram = design @ design.T
    gram.diagonal().add_(c.RIDGE)
    w = design.T @ torch.linalg.solve(gram, y*weight.sqrt())
    if not w.isfinite().all():
        raise ValueError("Invalid coefficients")
    return w, -(mean @ w)


def fit(directory, *, augment=False):
    directory.mkdir(parents=True, exist_ok=False)
    rows = list(samples())
    source = dict(TRAIN)
    if augment:
        source.update(c.trial.PINS)
        rows.extend((line, False) for group in c.OPENED for pair in c.pairs(group) for line in pair)
    x = [mask(t) for t, _ in rows]
    y = torch.tensor([1. if flag else -1. for _, flag in rows], dtype=torch.float64)
    vocabulary = sorted({u for words, _ in x for u in c.terms(words)})
    before = perf_counter()
    encoder = None if augment else c.role_vectors.Encoder()
    loaded = perf_counter()
    records = {}
    for mode in (("augmented",) if augment else ("words", "pooled")):
        start = perf_counter()
        if mode != "pooled":
            features = c.lexical(x, vocabulary)
        else:
            features = c.features([v for j in range(0, len(x), 16)
                                   for v in encoder(x[j:j+16])], mode)
        w, b = coefficients(features, y)
        path = directory/(mode+".pt")
        with path.open("xb") as stream:
            torch.save(dict(w=w, b=b, mode=mode, source=source, ridge=c.RIDGE,
                            vocab=vocabulary if mode != "pooled" else [],
                            encoder=None if mode != "pooled" else encoder.info), stream)
        records[mode] = dict(sha256=sha256(path.read_bytes()).hexdigest(),
                             parameters=w.numel()+1, bytes=path.stat().st_size,
                             seconds=round(perf_counter()-start, 5))
    return dict(rows=len(rows), edits=int((y > 0).sum()), weights=records, source=source,
                encoder=encoder.info if encoder else None, torch=str(torch.__version__),
                load_s=round(loaded-before, 5))


def load(mode, raw, row, encoder):
    if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("Changed repair file")
    data = torch.load(BytesIO(raw), weights_only=True, map_location="cpu")
    w, b, vocab = data.pop("w"), data.pop("b"), data.pop("vocab")
    lexical = mode in ("words", "augmented")
    source = {**TRAIN, **c.trial.PINS} if mode == "augmented" else TRAIN
    if mode not in ("words", "pooled", "augmented") or data != dict(
            mode=mode, source=source, ridge=c.RIDGE, encoder=None if lexical else encoder.info):
        raise ValueError("Mismatched classifier")
    width = len(vocab) if lexical else 384
    if (w.shape != (width,) or b.ndim or row["parameters"] != width+1
            or bool(vocab) != lexical or vocab != sorted(set(vocab))
            or not all(t.isfinite().all() and t.dtype == torch.float64 for t in (w, b))):
        raise ValueError("Invalid classifier")

    def predict(text):
        item = mask(text)
        x = c.lexical([item], vocab) if lexical else c.features(encoder([item]), mode)
        score = x[0] @ w + b
        if not score.isfinite():
            raise ValueError("Non-finite decision")
        return bool(score > 0)

    return predict


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--augment", action="store_true")
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        args = parser.parse_args()
        result = fit(args.directory, augment=args.augment)
    print(json.dumps(result, indent=2, sort_keys=True))
