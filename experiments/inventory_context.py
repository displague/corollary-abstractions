"""Train the matched background interventions in COUNT-TRANSFER.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from string import ascii_lowercase
from time import perf_counter
from unittest.mock import patch

import torch

import inventory_reader as reader


PIN = "d0a64ba4c68422e6c5d1ecdd01fd55c4f5c0295b8bc841a4520cefd8ad19936f"
ARMS = ("repeat", "diverse", "masked")
SELECTED = "masked"
DIRECTORY = reader.DIRECTORY.parent/"inventory-context"


def contexts():
    raw = Path(__file__).with_name("inventory_lesson.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != PIN:
        raise ValueError("Changed context examples")
    data = json.loads(raw)
    for k, size in dict(observations=36, questions=36, unsupported=24, unrelated=24).items():
        field = "{list}" if k in ("observations", "unsupported") else "{target}"
        if (len(data[k]) != size or len(set(data[k])) != size or
                any(s.count(field) != 1 or not s.isascii() for s in data[k])):
            raise ValueError("Invalid context")
    return data


def surround(pattern, field, words, labels):
    before, after = map(reader.tokens, pattern.split(field))
    return (*before, *words, *after), [0]*len(before)+labels+[0]*len(after)


def examples(arm):
    if arm not in ARMS:
        raise ValueError("Unknown treatment")
    original = list(reader.generated())
    context = contexts()
    fill, pick, mask = Random(1701), Random(1702), Random(1703)
    for i, (words, y, labels) in enumerate(original):
        def nonce(rng):
            return "".join(rng.choices(ascii_lowercase, k=10))

        # Keep invented nouns unique so their spelling doesn't enter the vocabulary.
        words = tuple(nonce(fill) if label in (2, 3) else w
                      for w, label in zip(words, labels, strict=True))
        if arm != "repeat":
            if y != (i % 6 >= 2):
                raise ValueError("Original lesson order changed")
            source = pick.choice(context["unsupported" if i % 6 == 0 else "observations"])
            query = pick.choice(context["unrelated" if i % 6 == 1 else "questions"])
            a, b = labels.index(1), len(labels)-labels[::-1].index(2)
            c, d = labels.index(3), len(labels)-labels[::-1].index(3)
            scene, left = surround(source, "{list}", words[a:b], labels[a:b])
            prompt, right = surround(query, "{target}", words[c:d], labels[c:d])
            words, labels = scene+prompt, left+right
            if arm == "masked":
                words = tuple(nonce(mask) if tag == 0 and w.isalpha() and reader.number(w) is None
                              and mask.random() < .25 else w
                              for w, tag in zip(words, labels, strict=True))
        if len(words) > reader.WIDTH:
            raise ValueError("Truncation would change the list")
        yield words, y, labels
    yield from original


def digest(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def train(arm, directory):
    rows = list(examples(arm))
    directory.mkdir(parents=True, exist_ok=False)
    receipts = {}
    for seed in reader.SEEDS:
        start = perf_counter()
        model = reader.train(rows, seed, False)
        if len(model.vocab) > 512:
            raise ValueError("Unsupported vocabulary size")
        key = f"words-{seed}"
        file = directory/(key+".pt")
        with file.open("xb") as handle:
            torch.save(dict(format=reader.FORMAT, vocab=model.vocab, blind=False, seed=seed,
                            weights=model.state_dict()), handle)
        raw = file.read_bytes()
        receipts[key] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                             parameters=sum(p.numel() for p in model.parameters()),
                             seconds=round(perf_counter()-start, 4))
    return dict(arm=arm, examples=len(rows), lengths=max(len(x) for x, _, _ in rows),
                source=digest(rows), contexts=PIN, labels=dict(Counter(y for _, y, _ in rows)),
                epochs=8, weights=receipts, torch=str(torch.__version__))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")):
        print(json.dumps(train(args.arm, args.directory), indent=2, sort_keys=True))
