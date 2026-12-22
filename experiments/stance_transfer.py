"""ADR 0053. Compare frozen, supervised, distilled and isolated readers."""

import argparse
from contextlib import contextmanager
import json
from unittest.mock import patch

import torch

from dissent_gate import digest_lf
from owned import Request, capitals
from relation_types import UNREADABLE, read
from stance_history import offline, persist, readers, run
from stance_reader import TRANSFER
import stance_trial as first
from train_stance_transfer import ROOT, verify_isolation

ARMS = ("balanced", *TRANSFER)
HISTORY = ROOT/"transfer_retention.json"
CASES = ROOT/"transfer_stance_cases.json"
OUTPUT = ROOT/"stance_transfer.json"


def addresses(text):
    """Permit supplied addresses for the symbolic control only. No learned reader sees these."""
    turn = read(text, ordinals=UNREADABLE)
    if turn:
        return Request(turn.tokens, turn.quantities, capitals(text, turn.tokens))


@contextmanager
def reference():
    with patch("owner_trial.request", addresses), patch("owned.request", addresses), \
            patch("stance_trial.request", addresses):
        yield


def original_intake(groups):
    # Supply the answer key's positions but keep chat's own intake check intact.
    with patch("owner_trial.request", addresses):
        scores, _ = first.score({}, first.Gold(), groups, details=False)
    return scores


def history():
    previous = json.loads(first.HISTORY.read_bytes())
    benchmark = json.loads(first.OUTPUT.read_bytes())
    if (digest_lf(first.CASES) != benchmark["cases_sha256_lf"]
            or digest_lf(first.HISTORY) != benchmark["history_sha256_lf"]):
        raise ValueError("Original trial changed")
    with readers(ARMS) as (hashes, _, panels, prior):
        for k, sha in hashes.items():
            if not k.startswith("stance-readers/") or "/balanced-" in k:
                if sha != previous["hashes"][k]:
                    raise ValueError("Historical checkpoint changed")
        for full, new in zip(panels["full"].models, panels["isolated"].models, strict=True):
            verify_isolation(full, new)
        groups = json.loads(first.CASES.read_bytes())
        earlier = {}
        original = first.outcomes(benchmark["scores"]["full"])
        for arm, panel in panels.items():
            scores, _ = first.score(prior, panel, groups, details=True)
            if arm in ("full", "balanced") and scores != benchmark["scores"][arm]:
                raise AssertionError("Older conversations did not reproduce")
            earlier[arm] = dict(counts=dict(first.counts(scores)),
                                losses=first.losses(original, first.outcomes(scores)))
    result = run(ARMS)
    if result["hashes"] != hashes:
        raise ValueError("Reader changed during historical comparison")
    for arm, data in result["results"].items():
        # Compare the exact archived JSON representation including tuples normalized to arrays.
        if arm in ("full", "balanced") and json.loads(json.dumps(data)) != previous["results"][arm]:
            raise AssertionError("History changed")
        data["as_at"] = earlier[arm]
        data["failures"].extend(earlier[arm]["losses"])
    result["original_sha256_lf"] = digest_lf(first.OUTPUT)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        if args.history:
            persist(history(), HISTORY, args.write)
            return
        record = json.loads(HISTORY.read_bytes())
        if record["original_sha256_lf"] != digest_lf(first.OUTPUT):
            raise ValueError("Older comparison changed")
        recorded = None if args.write else json.loads(OUTPUT.read_bytes())["measurements"]
        groups = json.loads(CASES.read_bytes())
        original = original_intake(groups)
        result = first.trial(groups, record, recorded, arms=ARMS, names=("au", "av"), reference=reference)
        result["scores"]["supplied_store_only"] = result["scores"].pop("supplied")
        result["scores"]["supplied_original_intake"] = original
        result["eligible_for_replacement"] = False  # Failed original intake and name novelty.
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        # All three continuations used the balanced schedule. Omit the untested replay-only arm.
        for group in result["overlap"].values():
            for key in list(group):
                if "_rehearsal-" in key:
                    del group[key]
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
