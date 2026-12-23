"""Certify the sixth writer, then grade sealed transcripts and selected addresses."""
from collections import Counter
from itertools import combinations
import json
from math import isfinite
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import binding_capture as capture
import turn_score as scoring
from turn_distractors import alternatives
from binding_reader import fit, wide, PIN
from turn_score import grade, prior, trial, old


ORDERED = "0e58b57c39357e987c666850f80ae5634c470b04ed1fc42a995889facd274dbf"
SUPPLEMENT = "81788dfe4327fcf6b7eab865a84ba0dc55e3a6f5a8ee58c72097dec162f94ad3"
KEY = "cfa2f96fd7a133bade1106004ba332973d41138349f2522722e092fa3e17c762"
REVIEW = "5c55c48326549e935dbe92ad6978f62d91a766eb5fff59480c6bbd4db80dfe7b"
GROUPS = ("pair",)*8+("echo",)*4+("operation",)*4+("support",)*8


def labels(histories, keys):
    if len(histories) != 48 or len(keys) != 48:
        raise ValueError("Expected 48 histories")
    expected = []
    operations = Counter()
    echo_only = 0
    for i, (lines, row) in enumerate(zip(histories, keys, strict=True)):
        group = GROUPS[i//2]
        if row["group"] != group or not row["reason"].strip():
            raise ValueError("Different group or empty reason")
        source = row["source"]
        slots = row["slots"]
        op = row["op"]
        value = row["value"]
        distractors = None
        if source is None:
            if value is not None or op != "none" or slots != [] or group != "support":
                raise ValueError("Spurious program")
        else:
            if (type(source) is not int or not 0 <= source < len(lines)-1 or type(value) is not int
                    or value < 0 or type(slots) is not list or len(slots) != 2
                    or any(type(k) is not int for k in slots) or op not in {o.name.lower() for o in grade.Op}):
                raise ValueError("Invalid source, value or operation")
            numbers = grade.amounts(lines[source])
            if (len(numbers) not in (3, 4) or len(set(numbers)) != len(numbers) or min(numbers) < 1
                    or max(slots) >= len(numbers) or min(slots) < 0):
                raise ValueError("Ambiguous source or missing position")
            operator = grade.Op[op.upper()]
            plan = fit.base.Program.decode((int(operator), *slots))
            if plan.execute(numbers, grade.Python) != value:
                raise ValueError("Invalid arithmetic")
            distractors = len(list(alternatives((int(operator), *slots), numbers)))
            digits = grade.amounts(lines[-1])
            if group == "echo":
                # A selector can identify the quantity to exclude.
                if len(digits) != 1 or digits[0] not in numbers:
                    raise ValueError("Missing selector")
            elif group == "pair" and digits:
                raise ValueError("Unexpected echo")
            operations[op] += 1
        expected.append(dict(row, focus=source if source is not None else -1, alternatives=distractors))
        if i % 2:
            prev = keys[i-1]
            if lines[:-1] != histories[i-1][:-1] or prev["value"] == value:
                raise ValueError("Unmatched contrast")
            if group == "support":
                if (source is None) == (prev["source"] is None):
                    raise ValueError("Expected a support contrast")
            else:
                same = set(slots) == set(prev["slots"])
                if (source != prev["source"] or same != (group == "operation")
                        or (op != prev["op"]) != (group == "operation")):
                    raise ValueError("Confounded contrast")
                if group == "echo":
                    echo_only += re.sub(r"[0-9]+", "#", lines[-1]) == re.sub(r"[0-9]+", "#", histories[i-1][-1])
    if len(operations) != 4 or min(operations.values()) < 2 or echo_only < 2:
        raise ValueError("Missing operator or digit-only controls")
    return expected


def proposals(rows, histories, expected):
    """Count the ranking before execution, including incomplete answers."""
    result = Counter()
    observed = []
    for i, (row, history, key) in enumerate(zip(rows, histories, expected, strict=True), 1):
        trace = row["traces"][-1] or {}
        event = row["decisions"][-1]
        if not event or not event["allowed"]:
            result["rejected" if event else "no attempt"] += 1
            continue
        index = len(history)-1-event["distance"]
        values = grade.amounts(history[index])
        pair = event.get("pair")
        if pair is None and event["outcome"] == "pair tie":
            result["pair tie"] += 1
            continue
        if not pair or tuple(pair) not in combinations(range(len(values)), 2):
            raise ValueError("Invalid proposal address")
        if "pairs" in event and event["pairs"] != len(values)*(len(values)-1)//2:
            raise ValueError("Bad proposal count")
        if key["source"] == index and sorted(key["slots"]) == list(pair):
            observed.append(i)
        if event["stage"] == "program":
            plan = fit.base.Program.decode(event["choice"])
            if sorted((plan.left, plan.right)) != list(pair):
                raise ValueError("Plan changed pair")
            answer = plan.execute(values, grade.Python)
            if "distance" in trace:
                if (answer is None or answer < 0 or trace["total"] != answer
                        or (trace["op"], *trace["slots"]) != (plan.op.name.lower(), plan.left, plan.right)):
                    raise ValueError("Different program or answer")
                result["executed"] += 1
            elif answer is not None and answer >= 0:
                raise ValueError("Lost legal answer")
            else:
                result["unexecuted"] += 1
        else:
            result[event["outcome"]] += 1
    return dict(stages=result, matched=observed)


def counters(data):
    if set(data["panel_totals"]) != set(fit.ARMS):
        raise ValueError("Missing conditions")
    for arm, row in data["panel_totals"].items():
        names = capture.public.POOLED if arm == "full" else (arm,)
        sizes = [event["pairs"] for runs in data["runs"].values() for name in names for r in runs[name]
                 for event in r["decisions"] if event and "pairs" in event]
        calls, retries, recomputed, close = row
        if (any(type(n) is not int for n in row) or calls != sum(sizes)
                or not 0 <= retries <= recomputed < calls or not 0 <= close < len(sizes)):
            raise ValueError("Bad native counters")


def breakdown(record):
    """Never substitute a correct number for an exact program."""
    exact = set(record.get("evidence", {}).get("exact", []))
    matches = set(record.get("selection", {}).get("matched", []))
    confirmed = set(record["reviewed"]["confirmed_pairs"])
    by_group = {}
    for j, group in enumerate(GROUPS, 1):
        row = by_group.setdefault(group, Counter())
        ids = {2*j-1, 2*j}
        row["reviewed"] += j in confirmed
        if group != "support":
            if "evidence" in record:
                row["exact"] += ids <= exact
            if "selection" in record:
                row["positions"] += ids <= matches
    return by_group


def run(data, shared, numeric, wait):
    histories = capture.histories()
    if (data["inputs"] != capture.INPUT or data["fits"] != PIN or data["interventions"] != len(histories)
            or set(data["runs"]) != {"split", "removed"}
            or any(set(r) != set(capture.READERS) for r in data["runs"].values())
            or grade.trial.digest(data, shared, numeric) != ORDERED or scoring.supplement(wait) != SUPPLEMENT):
        raise ValueError("Different sessions require a new blind review")
    expected = labels(histories, old.pinned("binding_keys.json", KEY))
    tags = old.pinned("binding_review.json", REVIEW)
    replies = scoring.anonymous(data, shared, numeric, wait)
    if [x["id"] for x in tags] != [x["id"] for x in replies]:
        raise ValueError("Missing or different review IDs")
    review = {t["id"]: scoring.annotation(t["value"]) for t in tags}
    if len(review) != len(replies) or any(type(t) not in (int, float) or not isfinite(t) or t < 0
                                          for t in data["setup"].values()):
        raise ValueError("Duplicate reply ID or invalid timing")
    counters(data)
    report = dict(ordered=ORDERED, supplement=SUPPLEMENT, keys=KEY, review=REVIEW, distinct=len(review),
                  **{k: v for k, v in data.items() if k != "runs"})
    scoring.references(report, shared, numeric, wait, histories, expected, review)
    report["no_alternative"] = [i for i, key in enumerate(expected, 1) if key["alternatives"] == 0]

    def candidates(history, raw):
        return wide.candidates(history[-4:], raw, wide.SLOTS)

    for mode, methods in data["runs"].items():
        store = report[mode] = {}
        removed = mode == "removed"
        schedule = [[row[-1]] for row in histories] if removed else histories
        for name, rows in methods.items():
            result = prior.score(name, rows, schedule, expected, review, removed=removed, candidates=candidates)
            if not removed:
                scoring.summarize(result, rows, trial.loss.public_chat.extract)
                if name not in ("wide", "plain", "frozen"):
                    result["selection"] = proposals(rows, histories, expected)
            store[name] = result
    for name in ("shared", "numeric", "wait"):
        report[name]["by_group"] = breakdown(report[name])
    for record in report["split"].values():
        record["by_group"] = breakdown(record)
    return report


if __name__ == "__main__":
    with capture.plain.offline():
        directory = Path(sys.argv[1])
        args = (*grade.trial.load(directory), json.loads((directory/"wait.json").read_bytes()))
        if sys.argv[2:] == ["anonymous"]:
            print(json.dumps(scoring.anonymous(*args), indent=2))
        elif sys.argv[2:] == ["digest"]:
            print(json.dumps([grade.trial.digest(*args[:3]), scoring.supplement(args[3])]))
        elif len(sys.argv) == 2:
            print(json.dumps(run(*args), indent=2, sort_keys=True))
        else:
            raise SystemExit("Expected directory and optional anonymous or digest")
