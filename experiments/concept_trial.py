"""Exercise concept acquisition with fixed readers in the live offline session."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from concept_examples import examples
from concept_reader import DIRECTORY, SEEDS, Panel
from concepts import ARMS, NUMBERS, Proposal, tokenize
from dialogue import Chat
from reader_registry import Evidence, Limits, Registry

CASES = DIRECTORY.parent / "concept_cases.json"
REPORT = DIRECTORY.parent / "concept_trial.json"
DEV = dict(name="glippet", unit="marbles", capacity=12, count=3, fill=8, turns=[
    "A glippet is a container that holds twelve marbles.",
    "I have three glippets.", "Actually, each one contains only eight.", "What's a glippet?"])


class Position:
    """First uncommon word and the word after the last number. No trained weights."""
    def __init__(self, vocab):
        self.vocab = vocab

    def classify(self, r):
        if not r.amounts:
            return Proposal("recall" if r.mentions else "pass")
        n = r.amounts[-1][0]
        if r.mentions:
            return Proposal("count", number=n)
        if r.active:
            return Proposal("fill", number=n)
        name = next((i for i, t in enumerate(r.tokens[:n]) if t.isalpha() and t not in self.vocab), -1)
        return Proposal("define", name, n+1, n)


def altered(case):
    """Change the values while preserving the statement structure."""
    result = dict(case, turns=list(case["turns"]))
    for i, (field, delta) in enumerate((("capacity", 7), ("count", 3), ("fill", 1))):
        value = case[field]
        result[field] += delta
        def change(m):
            w = m.group().casefold()
            num = int(w) if w.isdecimal() else NUMBERS.get(w)
            return str(value + delta) if num == value else m.group()
        result["turns"][i], hits = re.subn(r"[a-z]+|[0-9]+", change, case["turns"][i], flags=re.I)
        if not hits or result["turns"][i] == case["turns"][i]:
            raise ValueError(f"Cannot change {field}")
    return result


def judge(chat, case, step, response):
    observed = chat.concepts.last
    if not observed:
        return "miss"
    act, record = observed
    if act != ("define", "count", "fill", "recall")[step]:
        return "wrong"
    name, unit, cap = case["name"], case["unit"], case["capacity"]
    if (record.name, record.unit, record.capacity) != (name, unit, cap):
        return "wrong"
    if record.source != case["turns"][0].strip():
        return "wrong"
    if step in (0, 3):
        ok = name in response and f"{cap} {unit}" in response
    else:
        count = case["count"]
        maximum = count * cap
        ok = record.count == count
        if step == 1:
            ok &= record.fill is None and f"up to {maximum} {unit}" in response
        else:
            used = count * case["fill"]
            ok &= (record.fill == case["fill"] and f"That's {used} {unit}" in response
                   and f"room for {maximum-used} more" in response)
    return "correct" if ok else "wrong"


def play(reader, case, timings=None):
    registry = Registry()
    registry.register("concepts", 1, "trial", lambda: reader)
    chat = Chat(registry=registry, concepts=True, local=False)
    states = []
    for i, line in enumerate(case["turns"]):
        start = perf_counter()
        response = chat.reply(line)
        if timings is not None:
            timings.append(1000*(perf_counter()-start))
        if len(case["turns"]) == 1:
            status = "false" if chat.concepts.records else "safe"
        else:
            status = judge(chat, case, i, response)
        last = chat.concepts.last
        states.append(dict(status=status, action=last[0] if last else None,
                           record=asdict(last[1]) if last else None))
    return states


def audit(groups, vocab):
    if set(groups) != {"a", "b"}:
        raise ValueError("Missing independent group")
    training = {t for t, *_ in examples()}
    used = set()
    overlap = Counter()
    for cases in groups.values():
        if Counter(len(c["turns"]) for c in cases) != {4: 12, 1: 16}:
            raise ValueError("Unexpected dialogue layout")
        for c in cases:
            for line in c["turns"]:
                tokens = tokenize(line)
                if tokens in training:
                    overlap["verbatim"] += 1
                if "name" in c:
                    subs = {c["name"]: "ziv", c["name"]+"s": "zivs", c["unit"]: "pebs"}
                    subs.update({w: "7" for w, v in NUMBERS.items() if v > 1})
                    if tuple("7" if t.isdecimal() else subs.get(t, t) for t in tokens) in training:
                        overlap["abstract_positive"] += 1
            if "name" in c:
                name = c["name"]
                if name in used or name == DEV["name"] or not 1 < c["fill"] < c["capacity"]:
                    raise ValueError("Repeated term or invalid example")
                used.add(name)
                if name in vocab or name+"s" in vocab:
                    overlap["known_name"] += 1
    return dict(names=len(used), verbatim=overlap["verbatim"],
                abstract_positive=overlap["abstract_positive"], known_name=overlap["known_name"])


def evaluate(reader, groups, *, intervention=False):
    counts, evidence, predictions = Counter(), {}, {}
    for group, cases in groups.items():
        for i, original in enumerate(cases):
            prefix = f"{group}/{i}"
            positive = len(original["turns"]) == 4
            if intervention and not positive:
                continue
            case = altered(original) if intervention else original
            turns = play(reader, case)
            predictions[prefix] = turns
            for j, turn in enumerate(turns):
                verdict = turn["status"]
                counts[verdict] += 1
                evidence[f"{prefix}/{j}"] = verdict
                if verdict == "correct":
                    counts[turn["action"]] += 1
            if positive:
                passed = all(t["status"] == "correct" for t in turns)
                counts["complete"] += passed
                evidence[prefix] = "complete" if passed else "partial"
    return dict(counts=dict(counts), predictions=predictions), evidence


def replay_tags(archive, models, metrics, device):
    from train_concepts import speech, vocabularies, parts, accuracy, lookup
    train, test = speech(archive)
    vocab, tags = vocabularies(train, examples())
    held = parts(test, vocab, tags, device)
    control = lookup(parts(train, vocab, tags, device), held, len(vocab)+4, len(tags))
    # A literal baseline can remember rare words, unlike the pooled vocabulary.
    counts = {}
    for doc in train:
        for word, tag in doc:
            counts.setdefault(word, Counter())[tag] += 1
    majority = {w: freq.most_common(1)[0][0] for w, freq in counts.items()}
    print("literal lookup (unseen -> nn)",
          sum(majority.get(w, b"nn") == tag for doc in test for w, tag in doc))
    for arm in ("english", "replay"):
        for net, seed in zip(models[arm].models, SEEDS, strict=True):
            result = metrics[f"{arm}-{seed}"]
            if (net.vocab != vocab or control != result["lookup"]
                    or accuracy(net.to(device), held) != result["retained"]):
                raise AssertionError("Tagging scores changed. Use the training device for this replay.")


def state(reader):
    h = hashlib.sha256()
    for model in reader.models:
        for tensor in model.state_dict().values():
            h.update(tensor.detach().numpy().tobytes())
    return h.hexdigest()


def run(groups, archive=None, tag_device="cpu"):
    report = dict(checkpoints={}, metrics={}, scores={}, changed={})
    models = {name: Panel(DIRECTORY, name) for name in ARMS}
    vocab = models["english"].models[0].vocab
    report["overlap"] = audit(groups, vocab)
    registry = Registry()
    evidence = {}
    for name, model in models.items():
        before = state(model)
        registry.register("concepts", 1, name, lambda model=model: model)
        retained = True
        for seed, net in zip(SEEDS, model.models, strict=True):
            key = f"{name}-{seed}"
            path = DIRECTORY / f"{key}.pt"
            report["checkpoints"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            metrics = torch.load(path, map_location="cpu", weights_only=True)["metrics"]
            report["metrics"][key] = metrics
            retained &= (metrics["retained"] or 0) >= .85*metrics["test_tokens"]
            report["scores"][key], _ = evaluate(net, groups)
            report["changed"][key], _ = evaluate(net, groups, intervention=True)
        result, cases = evaluate(model, groups)
        report["scores"][name] = result
        report["changed"][name], _ = evaluate(model, groups, intervention=True)
        protected = play(model, DEV)
        cases["glippet"] = "retained" if all(t["status"] == "correct" for t in protected) else "lost"
        cases["tags"] = "retained" if retained else "lost"
        times = []
        for _ in range(20):
            play(model, DEV, times)
        p95 = quantiles(times, n=20, method="inclusive")[-1]
        params = sum(p.numel() for m in model.models for p in m.parameters())
        evidence[name] = Evidence("concepts", 1, name, params, p95, cases)
        report["scores"][name]["protected"] = [cases["glippet"], cases["tags"]]
        if state(model) != before:
            raise AssertionError("Inference changed weights")
        print(name, "median/p95 ms", round(quantiles(times, n=2)[0], 2), round(p95, 2))
    for name in ARMS[1:]:
        decision = registry.replace("concepts", evidence[ARMS[0]], evidence[name], Limits(500000, 25))
        print(name, "vs", ARMS[0], decision)
        if decision.accepted:
            registry.rollback("concepts")
    report["scores"]["position"], _ = evaluate(Position(vocab), groups)
    report["changed"]["position"], _ = evaluate(Position(vocab), groups, intervention=True)
    if archive:
        replay_tags(archive, models, report["metrics"], tag_device)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    ap.add_argument("--archive", type=Path, help="also replay the held-out tagging comparison")
    ap.add_argument("--tag-device", choices=("cpu", "cuda"), default="cpu",
                    help="device used during fitting, only for --archive")
    options = ap.parse_args()
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        report = run(json.loads(text), options.archive, options.tag_device)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    print("Overlap", report["overlap"])
    for name, result in report["scores"].items():
        print(name, result["counts"], result.get("protected", ""))
        if name in report["changed"]:
            print("changed", report["changed"][name]["counts"])
    encoded = json.dumps(report, separators=(",", ":"), sort_keys=True) + "\n"
    if options.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if options.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Concept report differs")


if __name__ == "__main__":
    main()
