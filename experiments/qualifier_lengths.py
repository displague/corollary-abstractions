"""ADR 0072. Replay unchanged readers on new pairs with fixed number positions."""

import argparse
from collections import Counter
import json

import torch

from owned import request
import qualifier_trial as trial
from target_trial import ROOT, digest_lf

CASES = ROOT/"equal_qualifier_cases.json"
OUTPUT = ROOT/"equal_qualifier_trial.json"


def shape(text):
    t = request(text)
    if not t or len(t.quantities) != 1:
        raise ValueError("Expected one amount")
    pos = t.quantities[0][0]
    stops = [i for i, w in enumerate(t.tokens) if w in (".", "?", "!")]
    left = max((i for i in stops if i < pos), default=-1)
    right = min((i for i in stops if i > pos), default=len(t.tokens))
    return dict(length=right-left-1, stops=stops, number=pos, total=len(t.tokens))


def diagnostic(groups):
    """A comparison given BOTH alternatives, used only to assess the test."""
    counts, rows = Counter(), {}
    for group, cases in groups.items():
        for i, case in enumerate(cases, 1):
            for kind, texts in case["pairs"].items():
                a, b = map(shape, texts)
                counts["direct_shorter"] += a["length"] < b["length"]
                counts["control_shorter"] += a["length"] > b["length"]
                counts["tie"] += a["length"] == b["length"]
                counts["fixed_stops"] += a["stops"] == b["stops"] and a["total"] == b["total"]
                counts["fixed_amount"] += a["number"] == b["number"]
                rows[f"{group}{i}/{kind}"] = [a, b]
    return dict(counts=dict(counts), rows=rows)


def run():
    saved = json.loads(trial.OUTPUT.read_bytes())
    if saved["cases"] != digest_lf(trial.CASES) or saved["history"] != digest_lf(trial.HISTORY):
        raise ValueError("Earlier qualifier evidence changed")
    seal = digest_lf(CASES)
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"bw", "bx"}:
        raise ValueError("Expected BW and BX")
    result = trial.run(False, cases_file=CASES)
    if (result["cases"] != seal or digest_lf(CASES) != seal
            or any(saved[k] != result[k] for k in ("training", "hashes", "sources", "history"))):
        raise ValueError("Different models or data")
    result.update(previous=digest_lf(trial.OUTPUT), earlier_lengths=diagnostic(json.loads(trial.CASES.read_bytes())),
                  lengths=diagnostic(groups))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    with trial.offline():
        trial.persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
