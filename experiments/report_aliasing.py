"""Count incompatible targets sharing the same reader input, per ADR 0046."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json

from report_trial import (CASES, CELLS, REPORT, audit, encode, events, models,
                          request, supplied)

OUTPUT = REPORT.with_name("report_aliasing.json")


def representation(turn, vocab, positions, mode):
    # Every key includes exactly the three arrays reaching the GRU.
    inputs = tuple(map(tuple, encode(turn, vocab)))
    if mode == "encoded":
        return inputs
    if mode == "raw":
        return inputs, turn.tokens
    if mode == "outside":
        return inputs, tuple(None if i in positions else w for i, w in enumerate(turn.tokens))
    raise ValueError("Unknown representation")


def ceiling(rows, mode):
    groups = defaultdict(list)
    for row in rows:
        groups[row[mode]].append(row)
    result = dict(groups=len(groups), turns=len(rows), conflicts=[])
    for field in ("basic", "detailed"):
        best = 0
        for members in groups.values():
            votes = Counter(row[field] for row in members)
            best += max(votes.values())
            if len(votes) > 1 and field == "detailed":
                result["conflicts"].append([row["id"] for row in members])
        result[field] = best
    return result


def run():
    trial = json.loads(REPORT.read_bytes())
    hashes, readers = models()
    if trial["hashes"] != hashes:
        raise ValueError("Changed readers")
    text = CASES.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != trial["cases_sha256_lf"]:
        raise ValueError("Changed cases")
    groups = json.loads(text)
    if audit(groups) != trial["baselines"]:
        raise ValueError("Changed labels")
    vocab = readers["full"].models[0].vocab
    if any(net.vocab != vocab for p in readers.values() for net in p.models):
        raise ValueError("Different vocabularies")
    samples, novel = [], Counter()
    for side, cases in groups.items():
        hits = {tuple(hit) for hit in trial["overlap"][side]["hits"]}
        for i, c in enumerate(cases, 1):
            for j, target in enumerate(events(c)[2:10], 3):
                t = request(target.text)
                p = supplied(target)
                roles = (p.name, p.unit, p.number, p.owner, p.speaker)
                flags = list(CELLS.values())[(j-3)//2]
                key = (p.act, p.scope, p.source, *roles)
                sample = dict(id=f"{side}{i}.{j}", basic=key, detailed=key+flags)
                for mode in ("encoded", "outside", "raw"):
                    sample[mode] = representation(t, vocab, roles, mode)
                samples.append(sample)
                if (i, j) not in hits:
                    novel["turns"] += 1
                    for arm in readers:
                        row = trial["scores"][arm][side]["rows"][i-1][j-3]
                        novel[arm+"_basic"] += row["basic"]
                        if row["precise"] is not None:
                            novel[arm+"_detailed"] += row["precise"]
    return dict(parent_sha256_lf=hashlib.sha256(REPORT.read_text(encoding="utf-8").encode()).hexdigest(),
                novel=dict(novel), **{mode: ceiling(samples, mode) for mode in ("encoded", "outside", "raw")})


def main():
    flags = argparse.ArgumentParser(description=__doc__)
    mode = flags.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = flags.parse_args()
    result = run()
    print(result)
    text = json.dumps(result, indent=2, sort_keys=True)+"\n"
    if args.write:
        with OUTPUT.open("xb") as out:
            out.write(text.encode())
    elif OUTPUT.read_text(encoding="utf-8") != text:
        raise SystemExit("Alias diagnostics changed")


if __name__ == "__main__":
    main()
