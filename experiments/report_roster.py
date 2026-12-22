"""Post-hoc role audit for ADR 0056. Never changes a chat or replaces its answers."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

from name_adjacency import (CASES, DESIGN, MEANINGS, OUTPUT as SOURCE, REPORTS,
                            ROOT, digest_lf, persist, targets, variant)

OUTPUT = ROOT/"report_roster.json"


def roster(steps):
    rows = set()
    for row in steps[:2]:
        d = row["decision"]
        if row["write"] and d and d["status"] == "saved":
            f = d["claim"]
            if f["owner"]:
                rows.add((f["owner"], f["name"], f["unit"]))
    return rows


def checks(rows, actual):
    speaker = actual["speaker"]
    introduced = any(person == speaker for person, _, _ in rows)
    record = (actual["owner"], actual["name"], actual["unit"])
    return dict(person=introduced, both=introduced and record in rows)


def inspect(path, expected, flags, modifier):
    fields = path["steps"]
    row = fields[4]
    d = row["decision"] or {}
    exact = path["resumed"]
    if row["attributed"] != bool(d and d["claim"]["speaker"]):
        raise ValueError("Inconsistent attribution")
    if not row["attributed"]:
        if exact or path["wrong_replay"]:
            raise ValueError("Missing attribution")
        return dict(outcome="missing")
    actual = d["claim"]
    if path["wrong_replay"] == exact:
        raise ValueError("Inconsistent verdict")
    differences = [key for key, value in asdict(expected).items() if actual.get(key) != value]
    for key, value in zip(("tentative", "possible"), flags, strict=True):
        if d.get(key) is not value:
            differences.append(key)
    if row["write"] or d["status"] != "withheld":
        differences.append("disposition")
    if exact and differences:
        raise ValueError("Bad reference score")
    rows = roster(fields)
    # Only the removal control uses the gold speaker. It cannot improve a prediction.
    removed = {r for r in rows if r[0] != expected.speaker}
    return dict(outcome="right" if exact else "wrong", differences=differences,
                speaker=actual["speaker"], modifier=actual["speaker"] == modifier,
                only_speaker=differences == ["speaker"], **checks(rows, actual),
                removed=checks(removed, actual)["person"])


def count(rows):
    stats = Counter()
    for entry in rows.values():
        verdict = entry["outcome"]
        stats[verdict] += 1
        if verdict == "missing":
            continue
        for key in ("person", "both", "removed", "modifier", "only_speaker"):
            stats[f"{verdict}_{key}"] += entry[key]
        stats[f"{verdict}_modifier_only"] += entry["modifier"] and entry["only_speaker"]
        for field in entry["differences"]:
            stats["different_"+field] += 1
    return dict(stats)


def run(cases, result):
    out = {}
    for condition, (modified, lower) in DESIGN.items():
        methods = result["scores"][condition]
        out[condition] = {}
        for name in ("checked", "supplied"):
            rows = {}
            for group, originals in cases.items():
                sessions = methods[name][group]["sessions"]["rows"]
                for i, (orig, family) in enumerate(zip(originals, sessions, strict=True)):
                    c = variant(orig, modified=modified, lower=lower)
                    for j, pair in zip(REPORTS, family, strict=True):
                        for meaning, path in zip(MEANINGS, pair, strict=True):
                            claims, flags = targets(c, i, meaning)
                            key = f"{group}{i+1}-{j}-{meaning}"
                            rows[key] = inspect(path, claims[j], flags, c["adverb"] if modified else "")
            stats = count(rows)
            print(condition, name, stats)
            out[condition][name] = dict(counts=stats, rows=rows)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = json.loads(SOURCE.read_bytes())
    if digest_lf(CASES) != source["cases_sha256_lf"]:
        raise ValueError("Changed cases")
    results = run(json.loads(CASES.read_bytes()), source)
    persist(dict(results=results, source_sha256_lf=digest_lf(SOURCE)), OUTPUT, args.write)


if __name__ == "__main__":
    main()
