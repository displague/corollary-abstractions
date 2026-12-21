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
from source_chat import Session, rate_registry
from external_rates import Ambiguous, Book, KEEP, MARKS, NUM, PASS, Reading, ROLES, adjacent
from source_reader import DIRECTORY, SEEDS, consensus, load
from train_source_reader import examples

CASES = DIRECTORY.parent / "source_cases.json"
REPORT = DIRECTORY.parent / "source_trial.json"


def nearest(request):
    """Exploratory control after reading D/E. Never used for chat."""
    pos = request.tokens.index(NUM)
    distances = [(abs(i-pos), token) for i, token in enumerate(request.tokens)
                 if token in MARKS]
    if not distances:
        return KEEP if request.prior else PASS
    distance = min(d for d, _ in distances)
    labels = {token for d, token in distances if d == distance}
    return ROLES[MARKS.index(labels.pop())] if len(labels) == 1 else PASS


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


def score(book, cases, decide=None, vocabulary=None, *, paired=False, support=False):
    live = decide is None
    if live:
        binding = rate_registry(DIRECTORY.parent).bind(
            "rates", 1, name="support" if support else "ordered")
    counts = Counter()
    predictions, complete, raw = [], [], []
    for case in cases:
        previous = None
        chat = Chat(book=book, compare=True, local=False) if live else None
        if live:
            session = chat.source = Session(book, binding)
        all_right = True
        for j, turn in enumerate(case["turns"]):
            expected = desired(turn)
            label = result = answer = text = None
            if live:
                text = chat.reply(turn["text"])
                if chat.source is not session:
                    raise AssertionError("Evaluation does not support session resets")
                result = chat.source.last
            else:
                try:
                    query = book.request(turn["text"], previous)
                except Ambiguous:
                    query = None
                if query:
                    label = decide(query)
                    result = query.resolve(label, vocabulary, strict=not support)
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


def audit(book, cases, name, training, mirrored=None):
    positives, negatives, revisions = [], [], 0
    overlap = swapped = negative = eligible = 0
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
                if mirrored is not None:
                    try:
                        q = book.request(t["text"])
                    except Ambiguous:
                        q = None
                    if q:
                        negative += q.tokens in training or q.tokens in mirrored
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
                eligible += 1
                overlap += q.tokens in training
                if mirrored is not None:
                    swapped += q.tokens in mirrored
            prior = target
    if (len(positives), revisions, len(negatives)) != {
            "a": (20, 10, 6), "b": (24, 6, 8), "c": (16, 0, 8),
            "d": (32, 16, 8), "e": (20, 0, 12)}[name]:
        raise ValueError("Unexpected sample size")
    if name in ("c", "e"):
        for x, y in zip(positives[::2], positives[1::2], strict=True):
            first, second = desired(x), desired(y)
            a, b = book.request(x["text"]), book.request(y["text"])
            if (first.known == second.known or first.row != second.row or first.value != second.value
                    or not a or not b or Counter(a.tokens) != Counter(b.tokens)):
                raise ValueError("Expected identical token bags and opposite input roles")
    if mirrored is not None:
        return dict(direct=overlap, mirrored=swapped, eligible_positive=eligible,
                    negative_either=negative)
    return overlap


def run(groups, *, followup=False):
    if set(groups) != set("de" if followup else "abc"):
        raise ValueError("Missing independent sample")
    report = {"hashes": {}, "overlap": {}, "scores": {}}
    training = {t for t, _, _ in examples()}
    mirrored = None
    readers = {}
    if followup:
        import source_support
        from train_source_support import training as support_examples
        support_tokens = {t for t, _ in support_examples()}
        training.update(support_tokens)
        mirrored = {source_support.mirror(t) for t in support_tokens}
        readers["support"] = [source_support.load(source_support.DIRECTORY, s) for s in SEEDS]
        for seed in SEEDS:
            path = source_support.DIRECTORY / f"support-{seed}.pt"
            report["hashes"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for arm in (("ordered",) if followup else ("ordered", "sorted")):
        readers[arm] = [load(DIRECTORY, arm, seed) for seed in SEEDS]
        for seed in SEEDS:
            path = DIRECTORY / f"{arm}-{seed}.pt"
            report["hashes"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    vocab = readers["ordered"][0].vocab
    for name, group in groups.items():
        book = Book.parse({"source": group["source"], "rates": group["rates"]})
        cases = group["cases"]
        report["overlap"][name] = audit(book, cases, name, training, mirrored)
        pairs = name in ("c", "e")
        scores = {"position": score(book, cases, adjacent, vocab, paired=pairs)}
        if followup:
            scores["old-chat"] = score(book, cases, paired=pairs)
            scores["ordered-relaxed"] = score(
                book, cases, lambda q: consensus(readers["ordered"], q),
                readers["support"][0].vocab, paired=pairs, support=True)
            scores["position-relaxed"] = score(book, cases, adjacent, readers["support"][0].vocab,
                                                paired=pairs, support=True)
        for arm, models in readers.items():
            options = dict(vocabulary=models[0].vocab, paired=pairs, support=arm=="support")
            for seed, model in zip(SEEDS, models, strict=True):
                scores[f"{arm}-{seed}"] = score(book, cases, model.classify, **options)
            scores[arm+"-agreement"] = score(
                book, cases, lambda q: consensus(models, q), **options)
            if arm == "support":
                scores["support-strict"] = score(book, cases, lambda q: consensus(models, q),
                                                  models[0].vocab, paired=pairs)
        scores["chat"] = score(book, cases, paired=pairs, support=followup)
        changed = replace(book, rates=tuple(replace(r, amount=2*r.amount) for r in book.rates))
        scores["changed"] = score(changed, cases, paired=pairs, support=followup)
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
    parser.add_argument("--followup", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    path = CASES.with_name("source_more.json") if args.followup else CASES
    output = REPORT.with_name("source_followup.json") if args.followup else REPORT
    cases = path.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected connection")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        report = run(json.loads(cases), followup=args.followup)
    report["cases_sha256_lf"] = hashlib.sha256(cases.encode()).hexdigest()
    print("masked training matches", report["overlap"])
    groups = report["scores"]
    for key in next(iter(groups.values())):
        print(key, *(dict(group[key]["counts"]) for group in groups.values()))
    if args.followup:
        # Keep this post-hoc comparison outside the original blind report.
        from train_source_support import training
        vocab = {word for tokens, _ in training() for word in tokens}
        for name, group in json.loads(cases).items():
            book = Book.parse({"source": group["source"], "rates": group["rates"]})
            result = score(book, group["cases"], nearest, vocab, paired=name=="e", support=True)
            print("exploratory nearest", name, dict(result["counts"]))
    text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        output.write_bytes(text.encode())
    if args.check and text != output.read_text(encoding="utf-8"):
        raise SystemExit("Source results or checkpoints differ")


if __name__ == "__main__":
    main()
