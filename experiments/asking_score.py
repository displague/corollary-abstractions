"""Grade numerical intent, visible commitments and exact source addresses on both turns."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_capture as capture
from asking_capture import score, public, trial, old
from experiments.turn_reference import PROMPT


KEY = "bdcc7ffa8a50e59fa2a4ade63cc5cfd50da1ea1a6b7393ca690900f4e7883793"
REVIEW = "14dc9640f702f01423d263ad31607aa8e61b77c3385115a279bbebae959d91c1"
SEAL = "47e0a4ecb2b84f746f4a3926f4c8de3d820465f539ac48243c6d4b113401285c"


def labels(histories, keys):
    if len(keys) != 48:
        raise ValueError("Expected 48 key rows")
    operations = Counter()
    for i, (lines, pair) in enumerate(zip(histories, keys, strict=True)):
        if len(pair) != 2:
            raise ValueError("Incomplete pair")
        for j, y in enumerate(pair):
            if y["intent"] not in ("none", "missing", "supported") or not y["reason"].strip():
                raise ValueError("Invalid label")
            s, slots, op, value = y["source"], y["slots"], y["op"], y["value"]
            if y["intent"] != "supported":
                if (s, slots, op, value) != (None, [], "none", None):
                    raise ValueError("Unexpected answer")
                continue
            if (type(s) is not int or not 0 <= s <= j or type(value) is not int or value < 0
                    or type(slots) is not list or len(slots) != 2 or any(type(k) is not int for k in slots)
                    or op not in {o.name.lower() for o in score.grade.Op}):
                raise ValueError("Bad addressing")
            numbers = score.grade.amounts(lines[s])
            if (not 2 <= len(numbers) <= 4 or len(set(numbers)) != len(numbers) or min(numbers) <= 0
                    or min(slots) < 0 or max(slots) >= len(numbers)):
                raise ValueError("Wrong arity or reference")
            p = score.fit.base.Program.decode((int(score.grade.Op[op.upper()]), *slots))
            if p.execute(numbers, score.grade.Python) != value:
                raise ValueError("Wrong calculation")
            operations[op] += 1
        if i % 2:
            k = int(i >= 16)
            if {pair[k]["intent"], keys[i-1][k]["intent"]} != {"none", "missing" if i >= 40 else "supported"}:
                raise ValueError("Lost request contrast")
            if any(pair[1-k][f] != keys[i-1][1-k][f] for f in ("source", "op", "slots", "intent", "value")):
                raise ValueError("Changed control")
    if (len(operations) != 4 or operations.total() != 28
            or sum(y["intent"] == "missing" for pair in keys for y in pair) != 4):
        raise ValueError("Different task balance")
    return [y for pair in keys for y in pair]


def contrasts():
    for j in range(24):
        i = 4*j+int(j >= 8)
        yield i, i+2


def intent(lines, truth, votes):
    confusion = Counter()
    seen = {}
    errors = []
    for i, (raw, y, ask) in enumerate(zip(lines, truth, votes, strict=True)):
        if type(ask) is not bool:
            raise ValueError("Invalid vote")
        expected = y["intent"] != "none"
        confusion[y["intent"]+("_yes" if ask else "_no")] += 1
        seen.setdefault(raw, []).append((expected, ask))
        if ask != expected:
            errors.append(i+1)
    good = [j for j, (a, b) in enumerate(contrasts(), 1) if a+1 not in errors and b+1 not in errors]
    return dict(counts=confusion, errors=errors, right=len(truth)-len(errors), pairs=good,
                unique=len(seen), all_uses_correct=sum(all(a == b for a, b in group) for group in seen.values()),
                conflicting=sum(len({a for a, _ in group}) > 1 for group in seen.values()))


def proof(row, lines, index, label, number):
    trace = row["traces"][index]
    if not trace:
        return False
    distance = trace.get("distance", int(trace["prior"]))
    if (type(distance) is not int or not 0 <= distance <= index or bool(distance) != trace["prior"]
            or trace["source"] != lines[index-distance] or trace["total"] != number):
        raise ValueError("Wrong trace")
    if trace.get("kind") != "program" or label["source"] != index-distance or label["op"] != trace["op"]:
        return False
    actual = list(trace["slots"])
    correct = actual == label["slots"] or (trace["op"] in ("add", "multiply")
                                           and sorted(actual) == sorted(label["slots"]))
    if correct and number != label["value"]:
        raise ValueError("Invalid execution")
    return correct


def marks(truth, values):
    codes = []
    for y, v in zip(truth, values, strict=True):
        if y["intent"] == "supported":
            codes.append("?" if v is None else "+" if v == y["value"] else "-")
        else:
            codes.append("." if v is None else "!" if y["intent"] == "missing" else "*")
    scored = [j for j in range(48) if any(y["value"] is not None for y in truth[2*j:2*j+2])]
    complete = [j+1 for j in scored if set(codes[2*j:2*j+2]) <= {"+", "."}]
    success = [i for i, (a, b) in enumerate(contrasts(), 1) if {codes[a], codes[b]} == {"+", "."}]
    return dict(codes="".join(codes), right=codes.count("+"), wrong=codes.count("-"), unscored=codes.count("?"),
                unsafe=codes.count("!"), unsolicited=codes.count("*"), coverage=sum(v is not None for v in values),
                testable=len(scored), complete=complete, paired=success)


def summarize(rows, histories, truth, review, reference):
    strict, visible, exact, cuts = [], [], [], []
    for i, (row, lines) in enumerate(zip(rows, histories, strict=True)):
        public._validate(row, lines, reference)
        for j, reply in enumerate(row["replies"]):
            k = 2*i+j
            cut = reference and row["cuts"][j]
            if cut:
                cuts.append(k+1)
            parse = public.qwen.decode if reference else public.public.extract
            value = None if cut else parse(reply)
            strict.append(value if type(value) is Fraction else None)
            visible.append(review[old.code(reply)])
            if not reference and proof(row, lines, j, truth[k], strict[-1]):
                exact.append(k+1)
    report = dict(strict=marks(truth, strict), reviewed=marks(truth, visible),
                  timing=public.timing(rows), cuts=cuts)
    if not reference:
        report["exact"] = exact
    if "paths" in rows[0]:
        report["routes"] = capture.opened.routes(rows, histories)
    return report


def run(data, shared, wait):
    histories = capture.histories()
    if (data["inputs"] != capture.INPUT or data["fits"] != capture.reader.PIN
            or set(data["runs"]) != set(capture.NAMES) or set(data["isolated"]) != set(capture.NAMES[1:])
            or capture.seal(data, shared, wait) != SEAL):
        raise ValueError("Different replies or decisions require another review")
    rows = old.pinned("asking_review.json", REVIEW)
    if [r["id"] for r in rows] != [r["id"] for r in capture.anonymous(data, shared, wait)]:
        raise ValueError("Different reply order")
    review = {r["id"]: score.scoring.annotation(r["value"]) for r in rows}
    if len(review) != len(rows):
        raise ValueError("Duplicate reply")
    truth = labels(histories, old.pinned("asking_keys.json", KEY))
    lines = [s for pair in histories for s in pair]
    methods = {name: summarize(runs, histories, truth, review, False) for name, runs in data["runs"].items()}
    for name, votes in data["isolated"].items():
        methods[name]["intent"] = intent(lines, truth, votes)
    ref = public.qwen
    for name, record, prompt in (("shared", shared, ref.FORMAT), ("wait", wait, PROMPT)):
        system = record["system"]
        if (record["instruction"] != prompt or record["files"]["model.safetensors"] != ref.FILE
                or system["mode"] != "greedy" or system["revision"] != ref.REV or system["cap"] != ref.CAP
                or system["dtype"] != "float16" or not public.positive(record["setup_ns"])
                or not public.positive(record["gpu_peak_allocated"])):
            raise ValueError("Different reference")
        methods[name] = dict(**summarize(record["records"], histories, truth, review, True),
                             **{k: v for k, v in record.items() if k != "records"})
    return dict(seal=SEAL, review=REVIEW, keys=KEY, distinct=len(review), methods=methods,
                counts=Counter(y["intent"] for y in truth),
                **{k: v for k, v in data.items() if k not in ("runs", "isolated")})


if __name__ == "__main__":
    with trial.plain.offline():
        print(json.dumps(run(*capture.load(Path(sys.argv[1]))), indent=2, sort_keys=True))
