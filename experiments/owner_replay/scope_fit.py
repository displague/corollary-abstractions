"""Train the existing sentence architecture on five new utterance types.

No access to test prompts, query boundaries, owner lists or answer data.
Only the positions of strings and digits are targets. See SCOPE.md.
"""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
import string
from time import perf_counter

import torch
from torch.nn import functional as F

from experiments.owner_choice import learn

HERE = Path(__file__).parent
ROOT = HERE.parent / "results"
DIRECTORY = ROOT / "inventory-properties"
MANIFEST = ROOT / "inventory_property_training.json"
TRAIN = "b939e522f121311401cf775fb5363d824443e7573b3caa3b43a5093ed02b79c2"
LABELS = ("limit", "now", "ask_limit", "ask_now", "other")
SLOTS = ("person", "place", "items", "n")
EPOCHS = 24
BATCH = 64
VERSION = "scope-v1"


def examples():
    text = (HERE / "scope_train.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != TRAIN:
        raise ValueError("Training language changed")
    patterns = json.loads(text)
    rows = [(i, t) for i, k in enumerate(LABELS) for t in patterns[k]]
    if len(set(t for _, t in rows)) != 200:
        raise ValueError("Expected 200 distinct patterns")
    return rows


def vocabulary(rows):
    freq = Counter()
    for _, pattern in rows:
        surface = pattern.format(**dict.fromkeys(SLOTS, ""))
        freq.update(t.lower() for t in learn.tokenize(surface))
    # Match the existing fixed embedding table. Ties in lexical order.
    keys = sorted(freq, key=lambda x: (-freq[x], x))[:154]
    if len(keys) != 154:
        raise ValueError("Unexpected vocabulary")
    return {w: i for i, w in enumerate(keys, start=4)}


def render(kind, pattern, rng):
    # Fresh anonymous surfaces every epoch. None belongs in the vocabulary.
    def name():
        return "".join(rng.choices(string.ascii_lowercase, k=8))
    values = (name().title(), name(), name()+"s", str(rng.randrange(2, 100)))
    line = pattern.format(**dict(zip(SLOTS, values, strict=True)))
    tokens = learn.tokenize(line)
    pointers = [tokens.index(w)+1 if w in tokens and kind != 4 else 0 for w in values]
    if kind != 4 and (not all(pointers[:3]) or bool(pointers[3]) != (kind < 2)):
        raise ValueError("Incomplete supervision")
    return tokens, pointers


def batch(rows, rng, vocab, arm):
    encoded = []
    for label, pattern in rows:
        tokens, positions = render(label, pattern, rng)
        ids, flags = learn.encode(tokens, vocab, arm)
        encoded.append((ids, flags, label, positions))
    return tuple(torch.tensor(t) for t in zip(*encoded))


def fit_one(arm, seed):
    rows = examples()
    vocab = vocabulary(rows)
    rng = Random(seed)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = learn.Reader(vocab, arm)
        opt = torch.optim.AdamW(model.parameters(), lr=.006)
        for _ in range(EPOCHS):
            expanded = rows * 8
            rng.shuffle(expanded)
            ids, flags, labels, roles = batch(expanded, rng, vocab, arm)
            for start in range(0, len(expanded), BATCH):
                sl = slice(start, start+BATCH)
                scores, pointers = model(ids[sl], flags[sl])
                loss = F.cross_entropy(scores, labels[sl]) + F.cross_entropy(pointers, roles[sl])
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
                opt.step()
    return model.eval().requires_grad_(False)


def variants():
    for arm in learn.ARMS:
        for seed in learn.SEEDS:
            yield f"{arm}-{seed}", arm, seed


def fit(directory, manifest):
    if directory.exists() or manifest.exists():
        raise FileExistsError("Preserve existing fits")
    directory.mkdir(parents=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    records = {}
    for key, arm, seed in variants():
        start = perf_counter()
        model = fit_one(arm, seed)
        path = directory / (key + ".pt")
        with path.open("xb") as stream:
            torch.save(dict(format=VERSION, vocab=model.vocab, state=model.state_dict(),
                            arm=arm, seed=seed, source=TRAIN), stream)
        records[key] = dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                            seconds=round(perf_counter()-start, 4),
                            parameters=sum(p.numel() for p in model.parameters()))
        print(key, records[key], flush=True)
    with manifest.open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(format=VERSION, source=TRAIN, epochs=EPOCHS, batch=BATCH,
                       checkpoints=records), f, sort_keys=True, indent=2)
        f.write("\n")


def load(directory=DIRECTORY, manifest=MANIFEST):
    info = json.loads(manifest.read_bytes())
    variants_by_key = {k: (a, s) for k, a, s in variants()}
    if (set(info["checkpoints"]) != variants_by_key.keys() or info["format"] != VERSION
            or info["source"] != TRAIN or info["epochs"] != EPOCHS or info["batch"] != BATCH):
        raise ValueError("Unexpected scope training manifest")
    models = {}
    for key, (arm, seed) in variants_by_key.items():
        record = info["checkpoints"][key]
        blob = (directory / (key+".pt")).read_bytes()
        if len(blob) != record["bytes"] or sha256(blob).hexdigest() != record["sha256"]:
            raise ValueError("Changed scope fit")
        data = torch.load(BytesIO(blob), weights_only=True, map_location="cpu")
        if ((data["format"], data["arm"], data["seed"], data["source"]) != (VERSION, arm, seed, TRAIN)
                or data["vocab"] != vocabulary(examples())):
            raise ValueError("Unexpected scope identity")
        with torch.random.fork_rng(devices=[]):
            model = learn.Reader(data["vocab"], arm)
        model.load_state_dict(data["state"])
        if (sum(p.numel() for p in model.parameters()) != record["parameters"]
                or not all(p.isfinite().all() and p.abs().max() <= 64 for p in model.parameters())):
            raise ValueError("Unexpected scope parameters")
        models[key] = model.eval().requires_grad_(False)
    return models


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, default=DIRECTORY)
    p.add_argument("--manifest", type=Path, default=MANIFEST)
    options = p.parse_args()
    torch.set_num_threads(1)
    fit(options.directory, options.manifest)
