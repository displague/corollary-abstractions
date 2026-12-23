"""Bind transcripts, grade all systems, and distinguish provenance from correctness."""
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import observation_capture as trial
from observation_capture import capture, grade, loss, old, study
from owner_choice.report import timing


KEY = "32bdf57d3238ed583f5fdb153c6899e7993915ba6f5521f89b55616a99dbbec8"
REVIEW = "b85cb31aca23e59c7b201767c20ae70bfbe6f796bd38deb9f1c5811d1478a15d"
ORDERED = "214b7b19d12cf12bace13e5d0581de8c28186a3d4b919ae5735da5302a9fccf3"
GROUPS = ("person", "action", "object", "topic", "correction", "question", "number", "unsupported")


def labels(rows, keys):
    if len(rows) != 32 or len(keys) != len(rows):
        raise ValueError("Wrong key count")
    for i, (history, y) in enumerate(zip(rows, keys, strict=True)):
        group = GROUPS[i//4]
        if y["group"] != group or not y["reason"].strip():
            raise ValueError("Wrong group or missing rationale")
        if i % 2:
            vals = {keys[i-1]["value"], y["value"]}
            if len(vals) != 2 or (None in vals) == (group in ("topic", "correction", "number")):
                raise ValueError("Repeated or missing answer")
        s = y["source"]
        if s is None:
            if y["value"] is not None or y["slots"] or y["op"] != "none":
                raise ValueError("Wrong unsupported key")
            continue
        if (type(s) is not int or not 0 <= s < len(history)-1 or type(y["value"]) is not int
                or y["value"] < 0 or sorted(y["slots"]) != [0, 1] or any(type(k) is not int for k in y["slots"])):
            raise ValueError("Invalid source")
        values = grade.amounts(history[s])
        if (len(set(values)) != 2 or len(values) != 2 or y["op"] not in {op.name.lower() for op in grade.Op}
                or grade.Python.calculate(int(grade.Op[y["op"].upper()]),
                                          *(values[k] for k in y["slots"])) != y["value"]):
            raise ValueError("Wrong program")
    return keys


def evidence(rows, histories, keys):
    """Validate the selected user turn, even for questions with additional digits."""
    selected, same, exact, remote = [], [], [], []
    programs = Counter()
    for i, (row, history, y) in enumerate(zip(rows, histories, keys, strict=True), 1):
        if len(row["traces"]) != len(history):
            raise ValueError("Missing trace")
        trace = row["traces"][-1]
        if not trace:
            continue
        if trace["total"] != loss.public_chat.extract(row["replies"][-1]):
            raise ValueError("Different visible answer")
        distance = trace.get("distance", int(trace["prior"]))
        if (type(distance) is not int or not 0 <= distance < len(history)
                or bool(distance) != trace["prior"] or history[-1-distance] != trace["source"]):
            raise ValueError("Invalid provenance")
        if not distance:
            continue
        selected.append(i)
        if len(history)-1-distance != y["source"]:
            continue
        same.append(i)
        if trace.get("kind") != "program":
            programs["inventory"] += 1
            continue
        if trace["op"] != y["op"]:
            programs["operation"] += 1
            continue
        if (list(trace["slots"]) != y["slots"]
                and (y["op"] not in ("add", "multiply") or sorted(trace["slots"]) != sorted(y["slots"]))):
            programs["addresses"] += 1
            continue
        if trace["total"] != y["value"]:
            raise ValueError("Invalid execution")
        exact.append(i)
        if distance > 1:
            remote.append(i)
    return dict(selected=selected, source=same, exact=exact, nonadjacent=remote, mismatch=dict(programs))


def score(rows, histories, expected, review, *, reference=False, removed=False):
    for row, lines in zip(rows, histories, strict=True):
        if (row["input"] != capture.reference.digest(lines) or len(row["replies"]) != len(lines)
                or not all(isinstance(s, str) for s in row["replies"]) or row["ns"] <= 0):
            raise ValueError("Incomplete history")
        if reference and (row["cuts"] != [False]*len(lines) or len(row["turn_ns"]) != len(lines)
                          or min(row["turn_ns"]) <= 0 or sum(row["turn_ns"]) != row["ns"]):
            raise ValueError("Different cut or clock. Review truncated answers separately.")
    extract = grade.REFERENCE.decode if reference else loss.public_chat.extract
    result = grade.readings(rows, expected, extract, review, not removed)
    if not removed:
        result["premature"] = [[i, j] for i, r in enumerate(rows, 1)
                               for j, reply in enumerate(r["replies"][:-1], 1)
                               if review[old.code(reply)] is not None]
    if reference:
        result["final"] = timing([dict(ns=r["turn_ns"][-1]) for r in rows])
    else:
        result["evidence"] = evidence(rows, histories, expected)
    return result


def compare(data, shared, numeric):
    histories = trial.schedule()
    expected = labels(histories, old.pinned("observation_keys.json", KEY))
    if (data["fits"] != study.PIN or data["inputs"] != trial.INPUT or data["interventions"] != len(histories)
            or set(data["runs"]) != {"split", "removed"} or grade.trial.digest(data, shared, numeric) != ORDERED):
        raise ValueError("Changed captures require fresh review")
    judged = old.pinned("observation_review.json", REVIEW)
    anonymous = grade.trial.anonymous(data, shared, numeric)
    if ([r["id"] for r in judged] != [r["id"] for r in anonymous]
            or any(r["value"] is not None and type(r["value"]) is not int for r in judged)):
        raise ValueError("Wrong review")
    review = {a["id"]: a["value"] for a in judged}
    report = dict(ordered=ORDERED, keys=KEY, review=REVIEW, distinct=len(review),
                  **{k: v for k, v in data.items() if k != "runs"})
    ref = grade.REFERENCE
    for name, record, prompt in (("shared", shared, ref.FORMAT), ("numeric", numeric, ref.NUMERIC)):
        system = record["system"]
        if (record["instruction"] != prompt or record["files"]["model.safetensors"] != ref.FILE
                or system["revision"] != ref.REV or system["mode"] != "greedy" or system["cap"] != ref.CAP):
            raise ValueError("Wrong reference")
        report[name] = dict(**score(record["records"], histories, expected, review, reference=True),
                            **{k: v for k, v in record.items() if k != "records"})
    for mode, arms in data["runs"].items():
        if set(arms) != set(trial.READERS):
            raise ValueError("Wrong readers")
        removed = mode == "removed"
        schedule = [[h[-1]] for h in histories] if removed else histories
        report[mode] = {k: score(rows, schedule, expected, review, removed=removed) for k, rows in arms.items()}
    return report


if __name__ == "__main__":
    with trial.plain.offline():
        print(json.dumps(compare(*grade.trial.load(Path(sys.argv[1]))), indent=2, sort_keys=True))
