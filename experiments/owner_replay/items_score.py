"""Compare frozen whole conversations and the sources actually cited by Chat."""
import argparse
from collections import Counter
import json
from pathlib import Path

from experiments import long_reference
from . import initial_facts_reference, initial_facts_score, items_audit as audit
from . import items_reference as fresh, items_sessions as study, live
from . import verbs_reference, verbs_score as score


KEYS = "bdb17d6b72082d1340d9fab7217800e921ccdee3b2573768a93f5521c52967dc"
READINGS = "e04cdaa4e67016c8ca508cea6fe95f04fabed7f49503a009fa5871796155a7c7"


def compare(a, b):
    if len(a) != len(b):
        raise ValueError("Unmatched outcomes")
    return dict(gained=sum(x == "+" and y != "+" for x, y in zip(a, b, strict=True)),
                lost=sum(x != "+" and y == "+" for x, y in zip(a, b, strict=True)))


def replay(directory, name):
    source, stem, pin, result = {
        "verbs": (verbs_reference, "verbs", score.KEYS, "initial_facts_opened"),
        "opening": (initial_facts_reference, "initial_facts", initial_facts_score.KEYS,
                    "initial_facts_fresh"),
    }[name]
    data = json.loads((directory/("after-"+name+".json")).read_bytes())
    score.validate(data, source, study.ARMS, study.PINS)
    prior = json.loads((score.verbs.model.fit.ROOT/(result+".json")).read_bytes())
    report = score.grade(data["methods"], data["traces"], dict(chat=data["header"]),
                         source, stem, pin, None)
    for method in ("plain", "joint"):
        if (report["methods"][method]["transcripts"] != prior["methods"][method]["transcripts"]
                or report["audit"].get(method) != prior["audit"].get(method)):
            raise ValueError("Different baseline history")
    report["changes"] = compare(*(report["methods"][m]["primary"]["codes"] for m in ("items", "joint")))
    return report


def slices(stories, keys, methods):
    parts = [audit.contrast(s, k) for s, k in zip(stories, keys, strict=True)]
    results = {}
    for name, report in methods.items():
        codes = report["primary"]["codes"]
        by_group = {}
        for group in sorted(set(parts)):
            sub = "".join(codes[8*i:8*i+8] for i, part in enumerate(parts) if part == group)
            by_group[group] = dict(right=sub.count("+"), wrong=sub.count("-"), unscored=sub.count("?"))
        results[name] = by_group
    counts = dict(stories=Counter(parts), target=Counter(str(k["target"]) for k in keys),
                  kind=Counter(k["kind"] for k in keys))
    plan = dict(stories=dict.fromkeys((*audit.ROLES, "all"), 4), target={"0": 8, "1": 8},
                kind=dict(now=8, limit=8))
    return dict(groups=parts, strict=results, **counts, deviations=[k for k in plan if counts[k] != plan[k]])


def run(directory, export=None):
    methods, traces, header = score.runs(directory, cohort=fresh, arms=study.ARMS, variants=study.PINS)
    ref = header["reference"]
    if (ref["system"]["revision"] != long_reference.REV or ref["system"]["mode"] != "greedy"
            or ref["system"]["cap"] != long_reference.CAP
            or ref["files"]["model.safetensors"] != long_reference.FILE):
        raise ValueError("Changed reference")
    report = score.grade(methods, traces, header, fresh, "items", KEYS, READINGS,
                         review=export is None, export=export)
    if export is not None:
        return report
    rows, keys = fresh.rows(), live.read("items_keys.json", KEYS)
    labels = score.expected(rows, keys)
    report["contrasts"] = slices(rows, keys, report["methods"])
    report["per_story"] = {
        k: {name: [result[name]["codes"][i:i+8] for i in range(0, len(labels), 8)]
            for name in ("primary", "reviewed")}
        for k, result in report["methods"].items()
    }
    report["changes"] = {k: compare(report["methods"]["items"]["primary"]["codes"],
                                    v["primary"]["codes"]) for k, v in report["methods"].items()}
    report["bindings"] = {k: audit.trace(rows, keys, labels, traces[k], methods[k]) for k in study.ARMS[2:]}
    dropped = json.loads((directory/"missing.json").read_bytes())
    if dropped["inputs"] != fresh.INPUTS or dropped["pins"] != study.PINS:
        raise ValueError("Unmatched omissions")
    report["dropped"] = {k: audit.missing(dropped["runs"], labels, k) for k in ("items", "omit")}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--export", type=Path)
    option.add_argument("--replay", choices=("verbs", "opening"))
    args = parser.parse_args()
    data = replay(args.directory, args.replay) if args.replay else run(args.directory, args.export)
    print(json.dumps(data, sort_keys=True, indent=2))
