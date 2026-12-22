"""ADR 0059. Test fallback policies on earlier chats before opening new material."""

import argparse
from collections import Counter
import json

import torch

from gap_trial import ROOT, Probe, digest_lf, factory, offline, persist
from person_chat import chats
import person_history as previous
import person_trial as first
from speaker_policy import Policy

OUTPUT = ROOT/"fallback_history.json"


def compare(old, result):
    changes, counts = {}, Counter()
    for key, pair in result["results"].items():
        for i, (a, b) in enumerate(zip(old["results"][key], pair, strict=True)):
            before = {k: v for k, v in a.items() if k != "rows"}
            if any(x is not None and x != y for x, y in zip(before["people"], b["people"], strict=True)):
                raise ValueError("A previous attribution changed during fallback")
            if before != b:
                changes[f"{key}/{i}"] = dict(before=before, after=b)
            counts["lost"] += before["complete"] and not b["complete"]
            counts["gained"] += b["complete"] and not before["complete"]
            counts["lost_names"] += max(0, before["speakers"]-b["speakers"])
            counts["extra_wrong"] += max(0, b["wrong_names"]-before["wrong_names"])
    return dict(counts=result["counts"], difference=dict(counts), changes=changes)


def run():
    strict = json.loads(previous.OUTPUT.read_bytes())
    old = json.loads(first.OUTPUT.read_bytes())
    if (digest_lf(first.CASES) != old["cases_sha256_lf"]
            or digest_lf(previous.OUTPUT) != old["history_sha256_lf"]):
        raise ValueError("Changed source cases")
    result = previous.run(policy="supported")
    if strict["sources"] != result["sources"] or strict["hashes"] != result["hashes"]:
        raise ValueError("Changed references")
    groups = json.loads(first.CASES.read_bytes())
    data = {}
    with previous.models() as (hashes, prior, pointer, panels):
        if old["hashes"] != hashes:
            raise ValueError("Changed checkpoints")
        probe = Probe(pointer.vocab, prior["owners"], pointer)
        for policy in ("open", "supported"):
            layer = Policy(policy, prior["owners"], panels["combined"])
            make = factory(dict(prior, speaker=layer), probe)
            for mode in ("present", "absent"):
                for kind in ("familiar", "taught"):
                    new = chats(make, groups, taught=kind == "taught", omit=mode == "absent",
                                times=[], keep=False)
                    original = old["paths"]["combined"][mode][kind]
                    key = f"{policy}-{mode}-{kind}"
                    data[key] = compare(original, new)
                    print(key, data[key]["difference"], flush=True)
    return dict(earlier=result, ba_bb=data, previous_sha256_lf=digest_lf(previous.OUTPUT),
                fresh_sha256_lf=digest_lf(first.OUTPUT))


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
