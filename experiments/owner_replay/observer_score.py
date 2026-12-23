"""Score frozen four-turn conversations. Review export never reads answer keys."""
import argparse
import json
from pathlib import Path

from . import live, live_score as score, observer_model, observer_reference as test
from .observer_sessions import ARMS


KEYS = "d123f1003fcfdeceea4a0836434cc9ca7990f178fc3314b1ba1af8e657a42f4f"
READINGS = "fb7c2f264a99125dd890748a8ecd7b88d12457e65a99db1c7f210e9c7f664cd7"


def keys():
    records = live.read("first_person_keys.json", KEYS)
    if [r["id"] for r in records] != [f"fp{i:02d}" for i in range(1, 17)]:
        raise ValueError("Changed key roster")
    return [dict(r, id=i) for i, r in enumerate(records, 1)]


def recordings(folder, mode):
    fresh = mode == "fresh"
    result = json.loads((folder/(mode+".json")).read_bytes())
    pin = test.INPUTS if fresh else live.INPUTS
    methods = result["methods"]
    traces = result["traces"]
    details = dict(chats=result["header"])
    if (result["inputs"] != pin or details["chats"]["ledger"] != observer_model.PIN
            or tuple(methods) != ARMS or tuple(traces) != ARMS[2:]
            or any(len(t) != 128 for t in traces.values())):
        raise ValueError("Unexpected Chat experiment")
    if fresh:
        reference = json.loads((folder/"reference.json").read_bytes())
        extra = reference.pop("methods")
        if reference["inputs"] != pin or tuple(extra) != ("reference",):
            raise ValueError("Wrong reference")
        details["reference"] = reference
        methods.update(extra)
    for rows in methods.values():
        if len(rows) != 128:
            raise ValueError("Missing sessions")
        for row in rows:
            if (type(row["ns"]) is not int or row["ns"] <= 0 or len(row["replies"]) != 4
                    or any(type(s) is not str or type(c) is not bool for s, c in row["replies"])):
                raise ValueError("Incomplete session")
    return methods, traces, details


def evaluate(folder, mode, *, anonymized=None, review=False):
    fresh = mode == "fresh"
    if not fresh and (mode != "previous" or anonymized or review):
        raise ValueError("Review is only for fresh recordings")
    methods, traces, details = recordings(folder, mode)
    rows = test.rows() if fresh else live.read("live_blind.json", live.INPUTS)
    entries, ids = score.anonymize(methods, prompts=live.schedule(rows))
    get_keys = keys if fresh else lambda: live.read("live_keys.json", score.KEYS)
    report = score.evaluate_records(
        methods, details, lambda: rows, entries, ids, get_keys,
        test.INPUTS if fresh else live.INPUTS, KEYS if fresh else score.KEYS,
        READINGS, "first_person_readings.json", anonymized=anonymized, review=review)
    if anonymized is not None:
        return report
    if not fresh:
        previous = json.loads((observer_model.fit.ROOT/"live_corrections.json").read_bytes())
        for k, old in (("plain", "plain"), ("incumbent", "augmented")):
            for field in ("primary", "transcripts"):
                if report["methods"][k][field] != previous["methods"][old][field]:
                    raise ValueError("Baseline changed since the previous comparison")
    from . import observer_audit
    report.update(observer_audit.audit(rows, get_keys(), methods, traces, fresh))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("mode", choices=("fresh", "previous"))
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--anonymized", type=Path)
    option.add_argument("--review", action="store_true")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.folder, args.mode, anonymized=args.anonymized, review=args.review),
                     sort_keys=True, indent=2))
