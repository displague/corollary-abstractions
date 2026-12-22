"""Fresh matched statements, measured separately from the full dialogue tests."""

import argparse
from collections import Counter
import json
from unittest.mock import patch

import torch

from concept_reader import Composed
from concepts import Record, tokenize
from object_reader import DIRECTORY, SEEDS
from object_roles import Complete
from relation_types import NUMERALS
from object_veto import Guarded
from relation_reader import Panel
from relation_retention import session
from relation_trial import state

CASES = DIRECTORY.parent / "definition_contrast_cases.json"
REPORT = DIRECTORY.parent / "definition_contrast.json"


def measure(rows, base, rules, reader):
    scores = Counter()
    answers = []
    for i, case in enumerate(rows):
        text = case["definition"]
        name = case["name"]
        where = "amount" if i < 12 else "name"
        for line in (text, case["contrast"]):
            tokens = tokenize(line)
            amounts = [j for j, word in enumerate(tokens)
                       if (int(word) if word.isdecimal() else NUMERALS.get(word)) == case["capacity"]]
            if not amounts or case["unit"] not in tokens or name not in tokens:
                raise ValueError(f"Check matched facts in pair {i+1}")
            if line == text and (amounts[0] < tokens.index(name)) != (where == "amount"):
                raise ValueError(f"Check definition order in pair {i+1}")
        chat = session(base, rules, objects=reader)
        reply = chat.reply(text)
        rec = Record(name, case["unit"], case["capacity"], text)
        ok = chat.concepts.records == {name: rec}
        scores[where] += ok
        scores["wrong"] += bool(chat.concepts.records) and not ok
        chat = session(base, rules, objects=reader)
        other = chat.reply(case["contrast"])
        bad = bool(chat.concepts.records)
        scores["false"] += bad
        scores[where+"_pairs"] += ok and not bad
        answers.append(dict(correct=ok, false=bad, reply=reply, contrast=other))
    return dict(scores=dict(scores), answers=answers)


def run():
    rows = json.loads(CASES.read_bytes())
    if len(rows) != 24 or len({row["name"] for row in rows}) != 24:
        raise ValueError("Unexpected contrast cases")
    base = Composed(DIRECTORY.parent/"concept-readers", "replay")
    rules = Panel(DIRECTORY.parent/"grammar-relations")
    reader = Guarded(DIRECTORY)
    nets = base.models + rules.models + reader.models
    before = [state(m) for m in nets]
    readers = {"prior": None, "checked": Complete(reader)}
    readers.update({f"bound-{seed}": m for seed, m in zip(SEEDS, reader.panel.models, strict=True)})
    report = {}
    for name, model in readers.items():
        report[name] = measure(rows, base, rules, model)
        print(name, report[name]["scores"])
    report["known"] = [c["name"] for c in rows if any(c["name"] in m.vocab for m in nets)]
    print("Known names", report["known"])
    if before != [state(m) for m in nets]:
        raise AssertionError("Checkpoint changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        text = json.dumps(run(), sort_keys=True, indent=2) + "\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(text.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != text:
        raise SystemExit("Definition contrast results changed")


if __name__ == "__main__":
    main()
