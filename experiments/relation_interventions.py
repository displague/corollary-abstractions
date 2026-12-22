"""Can a changed rule alone change the answer? Reuse visible dialogue frames."""

import argparse
import json
import re
from unittest.mock import patch

import torch

from concept_reader import Composed
from relation_reader import DIRECTORY, Panel
from relation_retrieval import Retrieved
from relation_trial import CASES, expected, score
from relation_types import NUMERALS

REPORT = DIRECTORY.parent / "relation_interventions.json"


def rename(case):
    a, b = case["name"], case["label"]
    rename_word = {a: b, b: a, a+"s": b+"s", b+"s": a+"s"}
    turns = [re.sub("[A-Za-z]+", lambda m: rename_word.get(m[0].lower(), m[0]), line)
             for line in case["turns"]]
    if any(x == y for x, y in zip(turns, case["turns"], strict=True)):
        raise ValueError("Missing name to exchange")
    return dict(case, name=b, label=a, turns=turns)


def move_boundary(case):
    # A strict comparison excludes ties, an inclusive one includes them.
    old = case["limit"]
    new = old + {"ge": 1, "le": -1, "gt": -1, "lt": 1}[case["op"]]
    turns = case["turns"].copy()
    words = [str(old), *(word for word, n in NUMERALS.items() if n == old)]
    new_word = next(word for word, n in NUMERALS.items() if n == new)
    turns[1], changes = re.subn(r"\b(?:" + "|".join(words) + r")\b",
                               lambda m: str(new) if m[0].isdecimal() else new_word,
                               turns[1], flags=re.I)
    revised = dict(case, limit=new, turns=turns)
    values = case["values"]
    flips = set(expected(case, values)) ^ set(expected(revised, values))
    ties = {i for i, v in enumerate(values, 1) if v == old}
    if changes != 1 or not ties or flips != ties or not 0 <= new <= case["capacity"]:
        raise ValueError("Expected exactly one threshold change that flips the tied items")
    return revised


def evaluate(base, reader, cases):
    def play(rows):
        predictions = score(rows, base, reader, supplied=False)["predictions"]
        out = {}
        for case, p in zip(rows, predictions, strict=True):
            answer = p["application"]
            if not (p["grounded"] and answer and answer["correct"]):
                continue
            rule, = p["rules"]
            if all(rule[k] == case[k] for k in ("name", "label", "op", "limit")):
                out[case["id"]] = answer["positions"]
        return out

    original = play(cases)
    swapped = play([rename(c) for c in cases])
    numeric = [c for c in cases if c["limit"] is not None]
    moved = play([move_boundary(c) for c in numeric])
    return dict(original=original, swapped=swapped, shifted=moved,
                same_on_swap=sum(swapped.get(k) == v for k, v in original.items()),
                numeric_original=sum(c["id"] in original for c in numeric),
                both_limits=sum(k in original and original[k] != v for k, v in moved.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--check", action="store_true")
    opts.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    groups = json.loads(CASES.read_bytes())
    cases = [dict(case, id=f"{group}{i+1}") for group in "ab"
             for i, case in enumerate(groups[group]) if len(case["turns"]) == 3]
    if len(cases) != 32 or sum(c["limit"] is not None for c in cases) != 16:
        raise ValueError("Unexpected number of conversations")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        base = Composed(DIRECTORY.parent / "concept-readers", "replay")
        ordered = Panel(DIRECTORY)
        models = dict(ordered=ordered, transfer=Panel(DIRECTORY, "transfer"),
                      retrieval=Retrieved(ordered.models[0].vocab))
        report = {name: evaluate(base, reader, cases) for name, reader in models.items()}
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    print(encoded)
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Intervention results changed")


if __name__ == "__main__":
    main()
