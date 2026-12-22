"""ADR 0073. Exchange the two sentences within each opened BW/BX message."""

import argparse
import json
from pathlib import Path
import tempfile

import torch

import qualifier_lengths as earlier
import qualifier_trial as trial
from target_trial import ROOT, digest_lf

OUTPUT = ROOT/"qualifier_order.json"


def swap(text):
    if not text.endswith(".") or text.count(".") != 2:
        raise ValueError("Expected two complete statements")
    left, right = text[:-1].split(". ")
    if not left or not right:
        raise ValueError("Empty statement")
    return right + ". " + left + "."


def run():
    saved = json.loads(earlier.OUTPUT.read_bytes())
    if saved["cases"] != digest_lf(earlier.CASES):
        raise ValueError("Equal-length cases changed")
    groups = json.loads(earlier.CASES.read_bytes())
    for cases in groups.values():
        for case in cases:
            for key, texts in case["pairs"].items():
                case["pairs"][key] = [swap(t) for t in texts]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)/"cases.json"
        path.write_bytes(json.dumps(groups, sort_keys=True).encode("utf-8"))
        result = trial.run(False, cases_file=path)
        if (result["cases"] != digest_lf(path)
                or any(saved[k] != result[k] for k in ("training", "hashes", "sources", "history"))):
            raise ValueError("Different models or data")
    result["previous"] = digest_lf(earlier.OUTPUT)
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
