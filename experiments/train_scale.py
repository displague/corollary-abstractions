"""Fit the masked reader and compare whole proposals with two controls.

Run from the repository root with python experiments/train_scale.py.
All checkpoints are local rebuildable artifacts. See scale_predictions.md.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import random

import torch
from torch.nn import functional as F

from scale_reader import BOUND, FACTORS, FIXED, IDS, OMIT, Q, TARGET, Reader
from scale_chat import CHECKPOINT

HERE = Path(__file__).resolve().parent
SEEDS = (11, 23, 47)

# Annotations identify positions in the generated utterance. They are
# removed before batching. All mentions have the same token Q.
ACTIVE = ("do X", "person do X", "doing X", "person aux do X")
PASSIVE = ("X does", "X is done", "X done", "X is doing", "X aux effect pre do")
HELD = ("keep H fixed", "H keep fixed", "H is fixed", "H fixed", "fixed H",
        "keep fixed H", "H aux keep fixed", "person keep H fixed")
QUESTION = (
    "query effect pre T if *", "query aux T effect if *", "query pre T if *",
    "query T if *", "T if *", "query aux * effect T", "query effect aux * effect pre T",
    "if * query effect pre T", "if * query aux T effect", "if * query effect T",
    "if * query is T", "* query pre T", "* query aux T effect", "* effect pre T",
    "query is T if *", "query aux * effect pre T", "query is effect pre T if *",
    "if *", "*",
)


def example(rng, split):
    """Single or same-voice pairs in train, mixed pairs or triples in test."""
    first = rng.choice([ACTIVE, PASSIVE])
    other = PASSIVE if first is ACTIVE else ACTIVE
    a = rng.choice(first)
    b = rng.choice(first if split == "train" else other).replace("X", "Y")
    link = rng.choice([" and ", " and ", " ", " but "])
    if split == "three":
        c = rng.choice(ACTIVE + PASSIVE).replace("X", "Z")
        body = a + link + b + " and " + c
    else:
        rejected = b.replace("Y", "R")
        forms = [
            a + link + b, a + " and " + b, a + " and " + b,
            a + " instead of " + rejected, "instead of " + rejected + " " + a,
            a + " not " + rejected, "not " + rejected + " but " + a,
            a + " but not " + rejected,
        ]
        if split == "train":
            held = rng.choice(HELD)
            forms += [a] * 4 + [a + link + held, held + link + a, a + " not N",
                                a + " instead of N", "not N but " + a]
        body = rng.choice(forms)
    question = rng.choice(QUESTION).replace("*", body)
    if split == "train" and "H" not in body and rng.random() < 0.40:
        qualifier = rng.choice(["if ", "pre ", ""]) + rng.choice(HELD)
        question = rng.choice([question + " " + qualifier, qualifier + " " + question])
    words = question.split()
    roles = {"T": TARGET, "X": BOUND, "Y": BOUND, "Z": BOUND, "H": FIXED,
             "R": OMIT, "N": OMIT}  # R has a rejected verb, N is a bare noun
    tokens = [Q if t in roles else IDS[t] for t in words]
    y = [roles.get(w, -100) for w in words]
    ptr = [-100] * len(words)
    arguments = iter(i for i, w in enumerate(words) if w in {"X", "Y", "Z", "R"})
    for i, t in enumerate(tokens):
        if t in FACTORS:
            j = next(arguments)
            ptr[i] = 0 if words[j] == "R" else j + 1
    if sorted(j-1 for j in ptr if j > 0) != [i for i, role in enumerate(y) if role == BOUND]:
        raise ValueError("inconsistent training attachment")
    return tokens, y, ptr


def dataset(split, size, seed):
    rng = random.Random(seed)
    # Weight distinct inputs equally. Reject conflicting generated annotations.
    rows = {}
    for _ in range(size):
        x, y, ptr = example(rng, split)
        if rows.setdefault(tuple(x), (y, ptr)) != (y, ptr):
            raise ValueError("conflicting training labels")
    return [(x, *labels) for x, labels in rows.items()]


def training_data():
    return dataset("train", 40000, 440)


def grammar_control(tokens):
    """Post-hoc rule from review. Tests whether the generator needs learning."""
    nouns = [i for i, t in enumerate(tokens) if t == Q]
    verbs = [i for i, t in enumerate(tokens) if t in FACTORS]
    y = [-100 if t != Q else TARGET for t in tokens]
    ptr = [-100] * len(tokens)
    if len(nouns) > len(verbs):
        nouns.pop(0 if IDS["if"] in tokens and nouns[0] < tokens.index(IDS["if"]) else -1)
    omit = set()
    for i, t in enumerate(tokens):
        if t in (IDS["not"], IDS["instead"]):
            omit.add(next((j for j in nouns if j > i), -1))
    for i, j in zip(verbs, nouns):
        ptr[i], y[j] = (0, OMIT) if j in omit else (j+1, BOUND)
    return y, ptr


def control(tokens, local):
    """Nearest noun vs. nearest on the verb's expected side, plus local cues."""
    nouns = [i for i, t in enumerate(tokens) if t == Q]
    y = [-100 if t != Q else TARGET for t in tokens]
    ptr = [-100] * len(tokens)
    for i, t in enumerate(tokens):
        if t not in FACTORS:
            continue
        candidates = nouns
        if local:
            left = t in (IDS["does"], IDS["done"])
            candidates = [j for j in nouns if (j < i) == left] or nouns
        j = min(candidates, key=lambda k: abs(k-i))
        omit = local and any(w in tokens[max(0, min(i, j)-2):min(i, j)]
                             for w in (IDS["not"], IDS["instead"]))
        ptr[i], y[j] = (0, OMIT) if omit else (j + 1, BOUND)
    if local:
        for i in nouns:
            if y[i] == TARGET and IDS["fixed"] in tokens[max(0, i-2):i+3]:
                y[i] = FIXED
    return y, ptr


CONTROLS = {"nearest": lambda x: control(x, False), "local": lambda x: control(x, True),
            "grammar_posthoc": grammar_control}


def batch(rows, device):
    n = max(len(x) for x, _, _ in rows)
    return tuple(torch.tensor([list(row[i]) + [pad] * (n - len(row[i])) for row in rows],
                              device=device) for i, pad in enumerate((0, -100, -100)))


def fit(seed, train, device):
    torch.manual_seed(seed)
    model = Reader().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=0.006)
    x, y, p = batch(train, device)
    model.train()
    for _ in range(12):
        for indices in torch.randperm(len(x), device=device).split(128):
            roles, links = model(x[indices])
            loss = (F.cross_entropy(roles.transpose(1, 2), y[indices])
                    + F.cross_entropy(links.transpose(1, 2), p[indices]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
    return model.cpu().eval()


@torch.inference_mode()
def exact(model, rows):
    # Evaluate at actual sequence length, just as in the interactive reader.
    hits = ordered = 0
    for n in sorted({len(row[0]) for row in rows}):
        x, y, p = batch([row for row in rows if len(row[0]) == n], "cpu")
        r, l = model(x)
        ok = ((r.argmax(-1) == y) | (y == -100)) & ((l.argmax(-1) == p) | (p == -100))
        hits += int(ok.all(dim=1).sum())
        # For the order-preserving grammar, equal roles and equal null
        # decisions imply the exact same one-to-one attachment.
        same_nulls = (l.argmax(-1) == 0) == (p == 0)
        valid = ((r.argmax(-1) == y) | (y == -100)) & (same_nulls | (p == -100))
        ordered += int(valid.all(dim=1).sum())
    return {"raw": hits, "ordered": ordered}


def run(device, challenge=False):
    train = training_data()
    tests = {s: dataset(s, 5000, i) for i, s in enumerate(("mixed", "three"))}
    if set(x for x, *_ in train).intersection(x for v in tests.values() for x, *_ in v):
        raise ValueError("training and synthetic evaluation overlap")
    results = {"training_inputs": len(train), "device": device, "torch": str(torch.__version__)}
    for name, rows in tests.items():
        results[name] = {"total": len(rows)}
        for tag, method in CONTROLS.items():
            results[name][tag] = sum(method(x) == (y, p) for x, y, p in rows)
    if challenge:
        from scale_challenge import score
        seen = {x for x, *_ in train}
        results["controls"] = {tag: score(None, seen, method) for tag, method in CONTROLS.items()}
    print(results, flush=True)
    for seed in SEEDS:
        model = fit(seed, train, device)
        if seed == SEEDS[0]:
            CHECKPOINT.parent.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), CHECKPOINT)
            results["parameters"] = sum(p.numel() for p in model.parameters())
        stats = {name: exact(model, rows) for name, rows in tests.items()}
        if challenge:
            stats["questions"] = score(model, seen)
        results[str(seed)] = stats
        print(seed, stats, flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--challenge", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(2)
    results = run(args.device, args.challenge)
    if args.report:
        args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
