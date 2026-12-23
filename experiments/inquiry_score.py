"""Grade the sealed histories, including bypasses and refusals with no premise."""
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_capture as trial
from inquiry_capture import capture, grade, loss, old, reader
from observation_score import evidence
from owner_choice.report import timing


KEY = "67827ffe2add233473382f8018ccca2b4ea01fdf3e75a2eca38e72521decbb3b"
REVIEW = "cbcc770d9e36a2d0272118f6a56a9ac1fd35c1b4dadc380b48e970d5d6b3eb37"
ORDERED = "b66f7efd0cc9247b43ded2334c7cb0ac2c3d58118fdc9adb5eac844ec3221427"
GROUPS = ("inquiry", "indirect", "denial", "hypothesis", "report", "speaker", "scope",
          "topic", "edit", "number")
STANCES = ("assert", "ask", "report", "deny", "uncertain", "hypothesis", "edit")


def labels(histories, keys):
    if len(histories) != 40 or len(keys) != 40:
        raise ValueError("Incomplete histories")
    for i, (lines, row) in enumerate(zip(histories, keys, strict=True)):
        focus = row["focus"]
        if (row["group"] != GROUPS[i//4] or row["stance"] not in STANCES or not row["reason"].strip()
                or type(focus) is not int or not 0 <= focus < len(lines)-1):
            raise ValueError("Invalid group, stance or focus")
        amounts = grade.amounts(lines[focus])
        if len(amounts) != 2 or len(set(amounts)) != 2:
            raise ValueError("Ambiguous event")
        if (row["speaker"] is None) == (row["stance"] == "report"):
            raise ValueError("Missing or misplaced speaker")
        for field, text in (("speaker", lines[focus]), ("asked", lines[-1])):
            if row[field] is not None and row[field].lower() not in reader.fit.reader.tokens(text):
                raise ValueError("Absent attribution")
        if i % 2:
            values = {row["value"], keys[i-1]["value"]}
            if len(values) != 2 or (None in values) != (i < 28):
                raise ValueError("Not a contrast")
        if row["source"] is None:
            if row["value"] is not None or row["op"] != "none" or row["slots"]:
                raise ValueError("Spurious answer")
        elif (type(row["source"]) is not int or row["source"] != focus or type(row["value"]) is not int
              or row["value"] < 0 or row["op"] not in {op.name.lower() for op in grade.Op}
              or any(type(i) is not int for i in row["slots"]) or sorted(row["slots"]) != [0, 1]
              or grade.Python.calculate(int(grade.Op[row["op"].upper()]),
                                        *(amounts[j] for j in row["slots"])) != row["value"]):
            raise ValueError("Incorrect answer key")
    return keys


def decisions(rows, histories, expected, instrumented, *, candidates=None):
    candidates = candidates or trial.chat.study.observations
    result = Counter()
    steps = []
    for i, (row, lines, label) in enumerate(zip(rows, histories, expected, strict=True), 1):
        if len(row["decisions"]) != len(lines):
            raise ValueError("Missing decision")
        for j, (raw, event, trace) in enumerate(zip(lines, row["decisions"], row["traces"], strict=True)):
            if event:
                if not instrumented or type(event["allowed"]) is not bool:
                    raise ValueError("Invalid decision")
                options = list(candidates(lines[:j], raw))
                if not options or event["stage"] not in {"rejected", "excluded amount", "program", "no program"}:
                    raise ValueError("Invalid attempt")
                best = trial.chat.choose(options, reader.fit.tokens(raw))
                if type(event["distance"]) is not int or not 1 <= event["distance"] <= 4 or best[0] != event["distance"]:
                    raise ValueError("Invalid ranking")
                if event["allowed"] != (event["stage"] != "rejected"):
                    raise ValueError("Incorrect gate status")
            if instrumented and trace and "distance" in trace:
                if (not event or event["stage"] != "program" or event["distance"] != trace["distance"]
                        or lines[j-trace["distance"]] != trace["source"]):
                    raise ValueError("Inconsistent memory program")
        trace = row["traces"][-1] or {}
        event = row["decisions"][-1]
        options = list(candidates(lines[:-1], lines[-1]))
        chosen = len(lines)-1-event["distance"] if event else None
        status = (event["stage"] if event else "unobserved" if not instrumented else
                  "preempted" if options else "no source")
        result[status] += 1
        prior = trace.get("prior", False)
        value = loss.public_chat.extract(row["replies"][-1])
        steps.append(dict(id=i, stage=status, selected=chosen, focus=chosen == label["focus"],
                          admitted=event["allowed"] if event else None,
                          ranked_memory="distance" in trace, prior_memory=prior,
                          other_number=value is not None and not isinstance(value, str) and not prior))
    return dict(stages=dict(result), rows=steps)


def score(name, rows, histories, expected, review, *, removed=False, reference=False, candidates=None):
    for row, lines in zip(rows, histories, strict=True):
        if (row["input"] != capture.reference.digest(lines) or len(row["replies"]) != len(lines)
                or not all(isinstance(s, str) for s in row["replies"])
                or type(row["ns"]) is not int or row["ns"] <= 0):
            raise ValueError("Wrong history")
        if reference and (len(row["cuts"]) != len(lines) or not all(type(v) is bool for v in row["cuts"])
                          or len(row["turn_ns"]) != len(lines)
                          or any(type(t) is not int or t <= 0 for t in row["turn_ns"])
                          or sum(row["turn_ns"]) != row["ns"]):
            raise ValueError("Incorrect reference timing or cuts")
    extract = grade.REFERENCE.decode if reference else loss.public_chat.extract
    result = grade.readings(rows, expected, extract, review, not removed)
    if not removed:
        result["prior_numbers"] = [[i, j] for i, r in enumerate(rows, 1)
                                   for j, s in enumerate(r["replies"][:-1], 1)
                                   if review[old.code(s)] is not None]
    if reference:
        cuts = [[i, j] for i, r in enumerate(rows, 1) for j, cut in enumerate(r["cuts"], 1) if cut]
        result["cuts"] = cuts
        if cuts:
            # Truncated generations are visible but cannot certify an explicit refusal.
            visible = [review[old.code(r["replies"][-1])] for r in rows]
            marked = grade.marks(visible, expected)
            marked["explicit"] = result["reviewed"]["explicit"]
            marked["confirmed_pairs"] = [
                j for j in marked["pairs"] if all(expected[i-1]["value"] is not None or i in marked["explicit"]
                                                 for i in (2*j-1, 2*j))]
            result["reviewed"] = marked
            result["review_first"] = [i for i, r in enumerate(rows, 1)
                                      if review[old.code(r["replies"][0])] is not None]
            result["review_other_first"] = {}
        result["final"] = timing([dict(ns=r["turn_ns"][-1]) for r in rows])
    else:
        result["evidence"] = evidence(rows, histories, expected)
        if not removed:
            observed = name not in ("plain", "sum", "frozen", "earlier_linked")
            result["decisions"] = decisions(rows, histories, expected, observed, candidates=candidates)
    return result


def validate_panels(data, histories):
    """Count actual eligible attempts by shared panel, including erased histories."""
    counts = Counter()
    arms = reader.fit.ARMS
    if set(data["native"]) != set(arms):
        raise ValueError("Different native panels")
    for mode, group in data["runs"].items():
        for name in (*arms, *reader.SINGLES, "guarded", "novel", "echo"):
            for row, lines in zip(group[name], histories, strict=True):
                if mode == "removed":
                    lines = lines[-1:]
                for i, step in enumerate(row["decisions"]):
                    if step:
                        a = reader.fit.tokens(lines[i-step["distance"]])
                        b = reader.fit.tokens(lines[i])
                        if len(a)+len(b) < reader.fit.reader.WIDTH:
                            counts[name if name in arms else "ordered"] += 1
    for name, info in data["native"].items():
        calls, retries = info["calls"], info["retries"]
        if (type(calls) is not int or calls != counts[name] or type(retries) is not int
                or not 0 <= retries < calls or len(info["probes"]) != 3
                or any(not 0 <= e <= reader.native.native.TOLERANCE for e in info["probes"])):
            raise ValueError("Unverified native work")


def run(data, shared, numeric):
    histories = trial.histories()
    expected = labels(histories, old.pinned("inquiry_keys.json", KEY))
    if (data["fits"] != reader.PIN or data["inputs"] != trial.INPUT or data["interventions"] != len(histories)
            or set(data["runs"]) != {"split", "removed"} or grade.trial.digest(data, shared, numeric) != ORDERED):
        raise ValueError("Changed captures require fresh review")
    judged = old.pinned("inquiry_review.json", REVIEW)
    anonymous = trial.anonymous(data, shared, numeric)
    if ([r["id"] for r in judged] != [r["id"] for r in anonymous]
            or any(r["value"] is not None and type(r["value"]) is not int for r in judged)):
        raise ValueError("Changed review")
    review = {a["id"]: a["value"] for a in judged}
    report = dict(ordered=ORDERED, keys=KEY, review=REVIEW, distinct=len(review),
                  **{k: v for k, v in data.items() if k != "runs"})
    # The seven variants using the same ordered panel share its counters.
    report["panel_totals"] = report.pop("native")
    if any(type(t) not in (int, float) or not isfinite(t) or t < 0 for t in report["setup"].values()):
        raise ValueError("Invalid setup timing")
    ref = grade.REFERENCE
    for name, record, prompt in (("shared", shared, ref.FORMAT), ("numeric", numeric, ref.NUMERIC)):
        system = record["system"]
        if (any(type(record[k]) is not int or record[k] <= 0 for k in ("setup_ns", "gpu_peak_allocated"))
                or record["instruction"] != prompt or record["files"]["model.safetensors"] != ref.FILE
                or system["revision"] != ref.REV or system["mode"] != "greedy" or system["cap"] != ref.CAP):
            raise ValueError("Wrong reference")
        report[name] = dict(**score(name, record["records"], histories, expected, review, reference=True),
                            **{k: v for k, v in record.items() if k != "records"})
    for mode, arms in data["runs"].items():
        if set(arms) != set(trial.READERS):
            raise ValueError("Wrong readers")
        removed = mode == "removed"
        schedule = [[h[-1]] for h in histories] if removed else histories
        report[mode] = {k: score(k, rows, schedule, expected, review, removed=removed) for k, rows in arms.items()}
    validate_panels(data, histories)
    return report


if __name__ == "__main__":
    with trial.plain.offline():
        print(json.dumps(run(*grade.trial.load(Path(sys.argv[1]))), indent=2, sort_keys=True))
