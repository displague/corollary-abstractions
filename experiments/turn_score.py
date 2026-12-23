"""Check the sealed answers, then grade all controls and earlier commitments."""
from collections import Counter
from fractions import Fraction
import json
from math import isfinite
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import turn_capture as capture
from turn_capture import old, grade, trial, reader, fit
import inquiry_score as prior
from experiments.turn_reference import PROMPT


KEY = "e0605fbdad2565d2bd6c4b9f44e3c24e6c34540e587e7b4ca7712ec4dbc04343"
REVIEW = "af2677d1d0a05ef261b2d45a124e54519ab9a8670493b74be385dd1950051f73"
ORDERED = "43c6e7f41473c436005453393bd19ddd54c57960a58e4a2016e0ce5531e3e863"
SUPPLEMENT = "4c64ef150cc7e33c21a2b8e0f1e59328bbc31e9eb0ca228786764ec9a67fd382"
GROUPS = ("comparison", "grouping", "proportion", "topic", "attribution", "scope")


def labels(histories, rows):
    if len(histories) != 48 or len(rows) != 48:
        raise ValueError("Incomplete writer")
    changed = 0
    expected = []
    operations = Counter()
    for i, (lines, row) in enumerate(zip(histories, rows, strict=True)):
        if row["group"] != GROUPS[i//8] or not row["reason"].strip():
            raise ValueError("Unaccounted group or rationale")
        if i % 2:
            pair = {rows[i-1]["value"], row["value"]}
            if (lines[:-1] != histories[i-1][:-1] or len(pair) != 2 or (None in pair) != (i >= 32)):
                raise ValueError("Invalid contrast")
            changed += i < 32 and rows[i-1]["op"] != row["op"]
        source = row["source"]
        if source is None:
            if row["value"] is not None or row["op"] != "none" or row["slots"] != []:
                raise ValueError("Unsupported question with a program")
        else:
            if (type(source) is not int or not 0 <= source < len(lines)-1
                    or type(row["value"]) is not int or row["value"] < 0
                    or row["op"] not in {o.name.lower() for o in grade.Op}
                    or any(type(j) is not int for j in row["slots"]) or sorted(row["slots"]) != [0, 1]):
                raise ValueError("Malformed program")
            amounts = grade.amounts(lines[source])
            if (len(amounts) != 2 or len(set(amounts)) != 2
                    or grade.Python.calculate(int(grade.Op[row["op"].upper()]),
                                              *(amounts[j] for j in row["slots"])) != row["value"]):
                raise ValueError("Source does not yield answer")
            operations[row["op"]] += 1
        expected.append(dict(row, focus=source if source is not None else -1))
    if changed < 12 or len(operations) != 4 or min(operations.values()) < 2:
        raise ValueError("Insufficient operation changes")
    return expected


def annotation(value):
    if value is None or type(value) is int:
        return value
    if isinstance(value, str):
        parsed = trial.loss.public_chat.parse(value)
        if isinstance(parsed, Fraction):
            return parsed
    raise ValueError("Expected a numeric commitment or null")


def summarize(result, rows, extract):
    """All earlier user turns are observations or remarks by construction."""
    early = []
    for i, record in enumerate(rows, 1):
        for j, s in enumerate(record["replies"][:-1]):
            number = extract(s)
            if ("cuts" not in record or not record["cuts"][j]) and number is not None and not isinstance(number, str):
                early.append([i, j+1])
    result["strict_prior_numbers"] = early
    different = []
    for j, (a, b) in enumerate(zip(rows[::2], rows[1::2], strict=True), 1):
        if (a["replies"][:-1] != b["replies"][:-1]
                or a.get("cuts", [])[:-1] != b.get("cuts", [])[:-1]):
            different.append(j)
    result["different_prefixes"] = different
    if "decisions" in result:
        decisions = result["decisions"]["rows"]
        result["same_selection"] = [
            j for j, (a, b) in enumerate(zip(decisions[::2], decisions[1::2], strict=True), 1)
            if a["selected"] is not None and a["selected"] == b["selected"]]
    for method, earlier in (("strict", early), ("reviewed", result["prior_numbers"])):
        marks = result[method]
        spoiled = {(i+1)//2 for i, _ in earlier}
        marks["quiet_pairs"] = [j for j in marks["confirmed_pairs"] if j not in spoiled and j not in different]
    return result


def outcomes(rows):
    """A selected program can fail execution. Count the actual memory reply separately."""
    stages = Counter()
    for row in rows:
        event = row["decisions"][-1]
        trace = row["traces"][-1] or {}
        if not event or "present" not in event:
            stages[event["stage"] if event else "unobserved"] += 1
            continue
        index = event["choice"]
        if (type(event["present"]) is not bool or
                (index is not None and (type(index) is not int or not 0 <= index < fit.MISSING))
                or (event["stage"] == "program") != (event["present"] and index is not None)):
            raise ValueError("Invalid program decision")
        if "distance" in trace:
            plan = fit.base.PROGRAMS[index]
            if (trace["op"], *trace["slots"]) != (plan.op.name.lower(), plan.left, plan.right):
                raise ValueError("Different executed addresses")
            stages["executed"] += 1
        elif not event["present"]:
            stages["missing"] += 1
        elif index is None:
            stages["tie"] += 1
        else:
            stages["unexecuted"] += 1
    return dict(stages)


def check_counters(data):
    totals = data["panel_totals"]
    if set(totals) != set(fit.ARMS):
        raise ValueError("Unexpected panels")
    for arm, row in totals.items():
        variants = (arm, *reader.SINGLES, "guarded") if arm == "full" else (arm,)
        calls = sum(bool(t and "present" in t) for arms in data["runs"].values()
                    for name in variants for r in arms[name] for t in r["decisions"])
        if (type(row["calls"]) is not int or type(row["retries"]) is not int
                or calls != row["calls"] or not 0 <= row["retries"] < calls):
            raise ValueError("Missing program calls")


def supplement(wait):
    return fit.digest([(r["input"], r["replies"], r["cuts"]) for r in wait["records"]])


def anonymous(data, shared, numeric, wait):
    all_replies = {r["answer"] for r in trial.anonymous(data, shared, numeric)}
    all_replies.update(s for r in wait["records"] for s in r["replies"])
    return [dict(id=old.code(s), answer=s) for s in sorted(all_replies, key=old.code)]


def references(result, shared, numeric, wait, histories, expected, review):
    ref = grade.REFERENCE
    for name, record, prompt in (("shared", shared, ref.FORMAT), ("numeric", numeric, ref.NUMERIC),
                                 ("wait", wait, PROMPT)):
        system = record["system"]
        if (any(type(record[k]) is not int or record[k] <= 0 for k in ("setup_ns", "gpu_peak_allocated"))
                or record["instruction"] != prompt or record["files"]["model.safetensors"] != ref.FILE
                or system["revision"] != ref.REV or system["mode"] != "greedy" or system["cap"] != ref.CAP
                or system["dtype"] != "float16"):
            raise ValueError("Wrong reference")
        rows = record["records"]
        values = prior.score(name, rows, histories, expected, review, reference=True)
        result[name] = dict(**summarize(values, rows, ref.decode),
                            **{k: v for k, v in record.items() if k != "records"})


def run(data, shared, numeric, wait):
    histories = capture.histories()
    if (data["inputs"] != capture.INPUT or data["fits"] != reader.PIN
            or data["interventions"] != len(histories) or set(data["runs"]) != {"split", "removed"}
            or any(set(r) != set(capture.READERS) for r in data["runs"].values())
            or grade.trial.digest(data, shared, numeric) != ORDERED or supplement(wait) != SUPPLEMENT):
        raise ValueError("Different sessions require independent review")
    expected = labels(histories, old.pinned("turn_keys.json", KEY))
    tagged = old.pinned("turn_review.json", REVIEW)
    visible = anonymous(data, shared, numeric, wait)
    if [r["id"] for r in tagged] != [r["id"] for r in visible]:
        raise ValueError("Changed blind review")
    review = {t["id"]: annotation(t["value"]) for t in tagged}
    if len(review) != len(visible) or any(type(t) not in (int, float) or not isfinite(t) or t < 0
                                          for t in data["setup"].values()):
        raise ValueError("Duplicate reply ID or invalid timing")
    result = dict(ordered=ORDERED, supplement=SUPPLEMENT, keys=KEY, review=REVIEW, distinct=len(review),
                  **{k: v for k, v in data.items() if k != "runs"})
    references(result, shared, numeric, wait, histories, expected, review)
    for mode, arms in data["runs"].items():
        store = result[mode] = {}
        removed = mode == "removed"
        schedule = [[row[-1]] for row in histories] if removed else histories
        for name, rows in arms.items():
            values = prior.score(name, rows, schedule, expected, review, removed=removed)
            if not removed:
                summarize(values, rows, trial.loss.public_chat.extract)
                if name in (*fit.ARMS, *reader.SINGLES, "guarded", "typed"):
                    values["program_stages"] = outcomes(rows)
            store[name] = values
    check_counters(data)
    return result


if __name__ == "__main__":
    with capture.plain.offline():
        directory = Path(sys.argv[1])
        args = (*grade.trial.load(directory), json.loads((directory/"wait.json").read_bytes()))
        if sys.argv[2:] == ["anonymous"]:
            print(json.dumps(anonymous(*args), indent=2))
        elif sys.argv[2:] == ["digest"]:
            print(json.dumps(supplement(args[-1])))
        elif len(sys.argv) == 2:
            print(json.dumps(run(*args), indent=2, sort_keys=True))
        else:
            raise SystemExit("Expected a directory and optional anonymous or digest")
