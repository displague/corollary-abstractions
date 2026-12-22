"""Inspect frozen scope votes on opened edit failures. No change to chat."""

import argparse
from collections import Counter
import json

import torch

from edit_checks import ACTIONS, CASES, OUTPUT as SOURCE, ROOT, answer, digest_lf, frozen, offline, persist, scenario
from owned import request
from owner_reader import encode
from write_check import votes

OUTPUT = ROOT/"edit_targets.json"


def inspect_reports(groups, score, vocab, nets):
    stats, seen, collisions, rows = Counter(), {}, {}, {}
    for group, cases in groups.items():
        for i, case in enumerate(cases):
            name = group+str(i+1)
            facts = scenario(case)
            for k, kind in enumerate(ACTIONS):
                target = facts[k+2]
                record = score["unchanged"]["rows"][name][kind]
                if kind == "correct":
                    for path in score.values():
                        r = path["rows"][name][kind]
                        strict = answer(r["questions"][0], facts[7], facts[0]) == "right"
                        if r["stale"] != strict:
                            raise ValueError("Old value and old evidence differ")
                t = request(target.text)
                if t is None:
                    stats["blocked"] += 1
                    continue
                code = tuple(map(tuple, encode(t, vocab)))
                label = name+"/"+kind
                seen.setdefault(code, []).append((label, kind))
                if len({act for _, act in seen[code]}) > 1:
                    collisions[seen[code][0][0]] = [s for s, _ in seen[code]]
                if kind != "correct" and not record["unauthorized"]:
                    continue
                if kind != "correct" and not record["false_edit"]:
                    raise ValueError("Unexpected alternative write")
                row = {}
                for arm, models in nets.items():
                    raw = votes(t, models)
                    if raw is None or len(raw) != 3:
                        raise ValueError("Invalid vote")
                    choice, n = Counter(raw).most_common(1)[0]
                    majority = choice if n > 1 else "split"
                    row[arm] = dict(votes=raw, majority=majority)
                    stats[f"{arm}/{kind}/{majority}"] += 1
                rows[label] = row
    return dict(counts=dict(stats), votes=rows, distinct=len(seen), collisions=collisions)


def run():
    source = json.loads(SOURCE.read_bytes())
    with frozen(edit_policies=True) as (hashes, nets, makers):
        if hashes != source["hashes"] or digest_lf(CASES) != source["cases"]:
            raise ValueError("Changed reading or source")
        vocab = makers["unchanged"]().owner_binding.load().models[0].vocab
        result = inspect_reports(json.loads(CASES.read_bytes()), source["scores"], vocab, nets)
        result["reference"] = digest_lf(SOURCE)
        print(result["counts"], result["distinct"], result["collisions"])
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
