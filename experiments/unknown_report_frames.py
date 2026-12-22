"""ADR 0054. Separate named roles from knowledge of an unknown verb's meaning."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

import torch

from dissent_gate import digest_lf
from owned import Reading, ReportReading, request
from owner_trial import supplied
from owner_reader import SEEDS
from stance_collisions import decision, key
from stance_history import OUTPUT as FIRST, offline, persist, readers
from stance_reader import ARMS, TRANSFER
from stance_transfer import HISTORY
from unquoted_lessons import CASES, ROOT, fixed

OUTPUT = ROOT/"unknown_report_frames.json"
MEANINGS = ("says", "thinks")


def frames(word):
    out = []
    for i in range(2, 6):
        readings = []
        for meaning in MEANINGS:
            f, flags = list(fixed(word, meaning))[i]
            readings.append(ReportReading(**asdict(supplied(f)), tentative=flags[0], possible=flags[1]))
        out.append((request(f.text), readings))
    return out


def group(cases, vocab):
    grouped = {}
    for rows in cases.values():
        for c in rows:
            word = c["word"]
            if word in vocab:
                raise ValueError("Expected a new verb")
            for i, (turn, readings) in enumerate(frames(word)):
                group = grouped.setdefault(key(turn, vocab), dict(frame=i, turn=turn, targets=readings, words=[]))
                if group["frame"] != i or group["targets"] != readings:
                    raise ValueError("Different semantic frame in this group")
                group["words"].append(word)
    return list(grouped.values())


def roles(predicted, expected):
    return (isinstance(predicted, Reading) and predicted.source == "attributed" and
            (predicted.speaker, predicted.owner) == (expected.speaker, expected.owner))


def name_present(predicted):
    return isinstance(predicted, Reading) and predicted.source == "attributed" and predicted.speaker >= 0


def evaluate(reader, groups):
    counts = Counter()
    rows = []
    for g in groups:
        predicted = reader.classify(g["turn"])
        counts["abstain"] += predicted is None
        counts["attributed"] += name_present(predicted)
        counts["roles"] += roles(predicted, g["targets"][0])
        exact = [predicted == y for y in g["targets"]]
        if sum(exact) > 1:
            raise AssertionError("Incompatible targets")
        counts["opaque_exact"] += sum(exact)
        rows.append(dict(frame=g["frame"], words=g["words"], opaque=decision(predicted), exact=exact,
                         attributed=name_present(predicted)))
    known = []
    for i, pair in enumerate(zip(*(frames(word) for word in MEANINGS), strict=True)):
        proposals = [reader.classify(t) for t, _ in pair]
        exact = [p == pair[j][1][j] for j, p in enumerate(proposals)]
        counts["known_pairs"] += all(exact)
        counts["known_exact"] += sum(exact)
        known.append(dict(frame=i, proposals=[decision(p) for p in proposals], exact=exact))
    return dict(counts=dict(counts), rows=rows, controls=known)


def run():
    with readers((*ARMS, *TRANSFER)) as (hashes, _, panels, _):
        earlier = json.loads(FIRST.read_bytes())["hashes"]
        expected = json.loads(HISTORY.read_bytes())["hashes"]
        if hashes != earlier | expected or hashes != expected | earlier:
            raise ValueError("Unexpected dependencies")
        groups = group(json.loads(CASES.read_bytes()), panels["full"].models[0].vocab)
        result = dict(hashes=hashes, source=digest_lf(CASES), inputs=len(groups),
                      turns=sum(len(g["words"]) for g in groups), scores={})
        scores = result["scores"]
        for name, panel in panels.items():
            scores[name] = evaluate(panel, groups)
            for model, seed in zip(panel.models, SEEDS, strict=True):
                scores[f"{name}-{seed}"] = evaluate(model, groups)
            print(name, scores[name]["counts"])
        baseline = scores["full"]["rows"]
        result["added_by_balanced"] = sum(
            new["attributed"] and not old["attributed"]
            for old, new in zip(baseline, scores["balanced"]["rows"], strict=True))
        print("inputs", len(groups), "turns", result["turns"], "new", result["added_by_balanced"])
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
