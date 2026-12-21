"""Frozen test of context-dependent modality and offline chat on new scripts."""

import argparse
import hashlib
from itertools import chain
import json
from unittest.mock import patch

import torch

from reference_continuations import continuations
from reference_reader import (DIRECTORY, LINKED, SEEDS, agree, encode, load, read, tensorize)
from reference_stories import stories
from reference_trial import gold, live, metrics, overlap

CASES = DIRECTORY.parent / "reference_more.json"
REPORT = DIRECTORY.parent / "reference_followup.json"


def verify(rows):
    if len(rows) != 24:
        raise ValueError("Expected twelve contrast pairs")
    for a, b in zip(rows[::2], rows[1::2]):
        i, j = gold(a), gold(b)
        if (not i or not j or i.subject != j.subject or i.scope == j.scope
                or i.index != j.index or a["history"][i.index] != b["history"][j.index]
                or a["query"] != b["query"]):
            raise ValueError("Expected a change of world with fixed author, passage and query")


def score(rows, models, *, paired=False, disconnect=False):
    batch = tensorize([encode(row["history"], row["query"], models[0].vocab) for row in rows])
    predictions = {}
    outputs = []
    for seed, model in zip(SEEDS, models, strict=True):
        result = model.infer(batch, disconnect=disconnect)
        outputs.append(result)
        oracle = [read(y, row["index"]) for y, row in zip(result, rows)]
        entry = metrics(rows, [read(y) for y in result], paired=paired, oracle=oracle)
        if paired:
            ok = [r.scope == row["scope"] for r, row in zip(oracle, rows)]
            entry["scope_pairs"] = [a and b for a, b in zip(ok[::2], ok[1::2])]
        predictions[str(seed)] = entry
    predictions["agreement"] = metrics(rows, [agree(list(group)) for group in zip(*outputs)],
                                       paired=paired)
    return predictions


def run(cases):
    verify(cases["d"])
    if len(cases["e"]) != 24 or sum(r["index"] == -1 for r in cases["e"]) != 8:
        raise ValueError("Unexpected live sample")
    report = {"d": {}, "e": {}, "hashes": {}}
    for arm, directory in (("previous", DIRECTORY), ("linked", LINKED)):
        models = [load(directory, seed) for seed in SEEDS]
        for seed in SEEDS:
            f = directory / f"reference-{seed}.pt"
            report["hashes"][f.relative_to(directory.parent).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
        report["d"][arm] = score(cases["d"], models, paired=True)
        with patch("socket.socket.connect", side_effect=AssertionError("Network connection")), \
                patch("local_dialogue.request", side_effect=AssertionError("Local model call")):
            rows, responses, displayed = live(cases["e"], directory)
        report["e"][arm] = score(rows, models)
        report["e"][arm]["displayed"] = metrics(rows, displayed)
        report["e"][arm]["responses"] = responses
        if arm == "linked":
            report["d"]["disconnected"] = score(cases["d"], models, paired=True, disconnect=True)
            report["parameters"] = sum(p.numel() for p in models[0].parameters())
            report["overlap"] = overlap(chain(stories(varied=True), continuations()), cases["d"]+rows)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    flags = ap.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    opts = ap.parse_args()
    torch.set_num_threads(1)
    report = run(json.loads(CASES.read_bytes()))
    for arm, results in report["d"].items():
        for seed, row in results.items():
            scopes = sum(row["scope_pairs"]) if "scope_pairs" in row else "n/a"
            print("d", arm, seed, "scope pairs", scopes,
                  "full pairs", row["both"], "exact", row["exact"])
    for arm, group in report["e"].items():
        result = group["displayed"]
        print("e", arm, "exact", result["exact"], "wrong", result["wrong_proposals"],
              "false alarms", result["false_alarm"])
    print("overlap", report["overlap"])
    text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if opts.write:
        REPORT.write_bytes(text.encode())
    if opts.check and text != REPORT.read_text(encoding="utf-8"):
        raise SystemExit("Scores, transcripts or checkpoints differ")


if __name__ == "__main__":
    main()
