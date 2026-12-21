"""Frozen comparison of source-grounded arithmetic. All inference runs offline."""

from collections import Counter
from dataclasses import asdict, replace
from fractions import Fraction
import hashlib
import json
import argparse
from unittest.mock import patch

import torch

from dialogue import Chat
from external_rates import Ambiguous, Book, Reading, ROLES, adjacent
from source_reader import DIRECTORY, SEEDS, consensus, load
from train_source_reader import examples

CASES = DIRECTORY.parent / "source_cases.json"
REPORT = DIRECTORY.parent / "source_trial.json"


def desired(turn):
    if turn["row"] is None:
        return None
    if turn["known"] not in ROLES or type(turn["value"]) is not int or turn["value"] < 1:
        raise ValueError("Invalid target")
    return Reading(turn["row"], turn["known"], turn["value"])


def check_answer(book, proposal, text):
    """Check public output against an independent calculation from source fields."""
    r = book.rates[proposal.row]
    units = (r.item, r.resource)
    amounts = (r.per, r.amount)
    i = ROLES.index(proposal.known)
    total = Fraction(proposal.value * amounts[1-i], amounts[i])
    if (not text.startswith(f"For {proposal.value} {units[i]}, I get {total} {units[1-i]}.")
            or f"[{book.source}, row {proposal.row+1}]" not in text):
        raise AssertionError("Answer or attribution disagrees with selected inputs")
    return str(total)


def score(book, cases, decide=None, vocabulary=None, *, paired=False):
    live = decide is None
    counts = Counter()
    predictions, complete, raw = [], [], []
    for case in cases:
        previous = None
        chat = Chat(book=book, compare=True, local=False) if live else None
        all_right = True
        for j, turn in enumerate(case["turns"]):
            expected = desired(turn)
            label = result = answer = text = None
            if live:
                text = chat.reply(turn["text"])
                result = chat.source.last
            else:
                try:
                    query = book.request(turn["text"], previous)
                except Ambiguous:
                    query = None
                if query:
                    label = decide(query)
                    result = query.resolve(label, vocabulary)
                    if result:
                        text, _ = book.answer(result)
            if result:
                answer = check_answer(book, result, text)
            previous = result
            if expected:
                right = result == expected
                counts["correct"] += right
                counts["revision" if j else "first"] += right
                counts["wrong"] += bool(result) and not right
                counts["miss"] += result is None
                all_right &= right
                raw.append(label == expected.known)
            else:
                counts["false"] += bool(result)
            predictions.append(dict(selected=asdict(result) if result else None,
                                    raw=label, result=answer, reply=text if live else None))
        if desired(case["turns"][0]):
            complete.append(all_right)
            if len(case["turns"]) == 2:
                counts["both_turns"] += all_right
    if paired:
        counts["pairs"] = sum(a and b for a, b in zip(complete[::2], complete[1::2], strict=True))
        if not live:
            counts["raw_pairs"] = sum(a and b for a, b in zip(raw[::2], raw[1::2], strict=True))
    return dict(counts=counts, predictions=predictions)


def audit(book, cases, name, training):
    positives, negatives, revisions = [], [], 0
    overlap = 0
    for case in cases:
        prior = None
        if len(case["turns"]) not in (1, 2):
            raise ValueError("Expected one or two user turns")
        for i, t in enumerate(case["turns"]):
            target = desired(t)
            if target is None:
                if len(case["turns"]) != 1:
                    raise ValueError("Negative must stand alone")
                negatives.append(t)
                continue
            if not 0 <= target.row < len(book.rates):
                raise ValueError("Target row out of range")
            positives.append(t)
            revisions += i
            try:
                q = book.request(t["text"], prior)
            except Ambiguous:
                q = None
            if q is not None:
                overlap += q.tokens in training
            prior = target
    if (len(positives), revisions, len(negatives)) != {
            "a": (20, 10, 6), "b": (24, 6, 8), "c": (16, 0, 8)}[name]:
        raise ValueError("Unexpected sample size")
    if name == "c":
        for x, y in zip(positives[::2], positives[1::2], strict=True):
            first, second = desired(x), desired(y)
            a, b = book.request(x["text"]), book.request(y["text"])
            if (first.known == second.known or first.row != second.row or first.value != second.value
                    or not a or not b or Counter(a.tokens) != Counter(b.tokens)):
                raise ValueError("Expected identical token bags and opposite input roles")
    return overlap


def run(groups):
    if set(groups) != {"a", "b", "c"}:
        raise ValueError("Missing independent sample")
    report = {"hashes": {}, "overlap": {}, "scores": {}}
    training = {t for t, _, _ in examples()}
    readers = {}
    for arm in ("ordered", "sorted"):
        readers[arm] = [load(DIRECTORY, arm, seed) for seed in SEEDS]
        for seed in SEEDS:
            path = DIRECTORY / f"{arm}-{seed}.pt"
            report["hashes"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    vocab = readers["ordered"][0].vocab
    for name, group in groups.items():
        book = Book.parse({"source": group["source"], "rates": group["rates"]})
        cases = group["cases"]
        report["overlap"][name] = audit(book, cases, name, training)
        pairs = name == "c"
        scores = {"position": score(book, cases, adjacent, vocab, paired=pairs)}
        for arm, models in readers.items():
            for seed, model in zip(SEEDS, models, strict=True):
                scores[f"{arm}-{seed}"] = score(book, cases, model.classify, vocab, paired=pairs)
            scores[arm+"-agreement"] = score(
                book, cases, lambda q: consensus(models, q), vocab, paired=pairs)
        scores["chat"] = score(book, cases, paired=pairs)
        changed = replace(book, rates=tuple(replace(r, amount=2*r.amount) for r in book.rates))
        scores["changed"] = score(changed, cases, paired=pairs)
        for a, b in zip(scores["chat"]["predictions"], scores["changed"]["predictions"], strict=True):
            if a["selected"] != b["selected"]:
                raise AssertionError("Source value influenced the interpretation")
            if a["selected"] and a["result"] == b["result"]:
                raise AssertionError("Source intervention did not change the result")
        report["scores"][name] = scores
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    cases = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected connection")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        report = run(json.loads(cases))
    report["cases_sha256_lf"] = hashlib.sha256(cases.encode()).hexdigest()
    print("masked training matches", report["overlap"])
    a, b, c = (report["scores"][g] for g in "abc")
    for key in a:
        print(key, dict(a[key]["counts"] + b[key]["counts"]), dict(c[key]["counts"]))
    text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        REPORT.write_bytes(text.encode())
    if args.check and text != REPORT.read_text(encoding="utf-8"):
        raise SystemExit("Source results or checkpoints differ")


if __name__ == "__main__":
    main()
