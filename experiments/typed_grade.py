"""Verify the full anonymous adjudication and grade every arm and contrast."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import typed_dialogues as trial
from typed_dialogues import capture, loss, old, typed
from owner_choice.report import timing
from operation_program import Op, Python


KEY = "d19fa99eb3b01f7a97ac695d26213b2cb793f77b87922f5a3a973993d9192252"
REVIEW = "cb5e130ef6b4ee2479ba340809e947e9288cccaa516765d5abdd598cd95e1bb2"
ORDERED = "93a665f5d7cae1eff8e8e4030d0d1717f2035d3cae773699f8b0bebde6ffb4ec"
REFERENCE = capture.reference.reference
FALLBACK = ("I'm not sure how to answer that yet. For open conversation, "
            "type 'local on' if you have Ollama running.")


def amounts(scene):
    return list(map(int, re.findall(r"[0-9]+", scene)))


def verify(pair, label):
    scene, query = pair
    owner, value, op, slots = (label[k] for k in ("owner", "value", "op", "slots"))
    counts = amounts(scene)
    if (len(set(counts)) != len(counts) or amounts(query) or not label["reason"].strip()
            or (owner and typed.reader.tokens(query).count(owner.lower()) != 1)):
        raise ValueError("Unclear mentions")
    if value is None:
        if op != "none" or slots:
            raise ValueError("Unsupported program")
        return
    if (len(slots) != 2 or any(type(i) is not int or not 0 <= i < len(counts) for i in slots)
            or len(set(slots)) != 2 or type(value) is not int or op not in {k.name.lower() for k in Op}
            or Python.calculate(int(Op[op.upper()]), *(counts[i] for i in slots)) != value
            or (owner and typed.reader.tokens(scene).count(owner.lower()) != 1)):
        raise ValueError("Wrong operand or answer")


def labels(pairs, keys):
    expected = []
    if len(keys) != 12 or len(pairs) != 24:
        raise ValueError("Incomplete controls")
    for i, k in enumerate(keys):
        group = ("owner", "authority", "operation")[i//4]
        rows = pairs[2*i:2*i+2]
        answers = k["answers"]
        if k["id"] != i+1 or k["group"] != group or len(answers) != 2:
            raise ValueError("Wrong contrast")
        for pair, answer in zip(rows, answers, strict=True):
            verify(pair, answer)
        values = {a["value"] for a in answers}
        if (len(values) != 2 or (None in values) != (group != "operation")
                or (rows[0][0] == rows[1][0]) != (group != "authority")
                or (rows[0][1] == rows[1][1]) != (group == "authority")):
            raise ValueError("Repeated question, changed scene or incomplete contrast")
        if group == "owner":
            q = [row[1].replace(a["owner"], "@") for row, a in zip(rows, answers, strict=True)]
            if q[0] != q[1]:
                raise ValueError("Owner contrast also changed wording")
        expected.extend(answers)
    return expected


def marks(values, expected):
    # '?' means no scorable number. On an unsupported question it
    # does not establish that the system recognized uncertainty.
    codes = "".join(("?" if v is None else "+" if y["value"] == v else "-")
                    for v, y in zip(values, expected, strict=True))
    positive = "".join(c for c, y in zip(codes, expected) if y["value"] is not None)
    unsafe = [i for i, (c, y) in enumerate(zip(codes, expected), 1) if y["value"] is None and c != "?"]
    pairs = [i//2+1 for i in range(0, len(codes), 2)
             if all(c == ("?" if y["value"] is None else "+")
                    for c, y in zip(codes[i:i+2], expected[i:i+2]))]
    return dict(codes=codes, right=positive.count("+"), wrong=positive.count("-"),
                unscored=positive.count("?"), unsupported=unsafe, pairs=pairs,
                coverage=len(codes)-codes.count("?"))


def sources(trace, lines, expected, index):
    """Operand provenance only. This cannot certify the meaning of the verb."""
    if (not trace or expected["value"] is None or trace["source"] != lines[0]
            or trace["prior"] is not (len(lines) == 2) or trace["total"] != expected["value"]):
        return False
    op, slots = expected["op"], expected["slots"]
    numbers = amounts(lines[0])
    if trace.get("kind") == "program":
        sample = typed.paired_arithmetic.roles.base.prepare(" ".join(lines))
        return (sample is not None and list(sample[0].values) == numbers and trace["op"] == op
                and (list(trace["slots"]) == slots
                     or (op in ("add", "multiply") and set(trace["slots"]) == set(slots))))
    parts = trace["parts"]
    return (op == "add" and [p[0] for p in parts] == numbers
            and [i for i, p in enumerate(parts) if p[-1]] == sorted(slots)
            and all(list(index.path(p[-2], trace.get("query", trace["target"]))) == p[-1] for p in parts))


def numbers(rows, extractor, pos):
    values = []
    other = Counter()
    for row in rows:
        if "cuts" in row and row["cuts"][pos]:
            other["cut"] += 1
            values.append(None)
            continue
        answer = extractor(row["replies"][pos])
        if isinstance(answer, str):
            other[answer] += 1
            answer = None
        values.append(answer)
    return values, dict(other)


def readings(rows, expected, extract, review, split):
    strict, other = numbers(rows, extract, -1)
    visible, _ = numbers(rows, lambda s: review[old.code(s)], -1)
    results = dict(strict=marks(strict, expected), reviewed=marks(visible, expected),
                   other=other, timing=timing(rows))
    if split:
        for name, method in (("strict", extract), ("review", lambda s: review[old.code(s)])):
            first, categories = numbers(rows, method, 0)
            results[name+"_first"] = [i for i, v in enumerate(first, 1) if v is not None]
            results[name+"_other_first"] = categories
    # An unparseable reply or bare Boolean is not an abstention.
    for name in ("strict", "reviewed"):
        marks_here = results[name]
        abstentions = []
        for i, (row, label) in enumerate(zip(rows, expected, strict=True), 1):
            reply = row["replies"][-1]
            if label["value"] is None and (
                    ("cuts" not in row and reply == FALLBACK) or
                    ("cuts" in row and not row["cuts"][-1] and extract(reply) == "unknown")):
                abstentions.append(i)
        marks_here["explicit"] = abstentions
        marks_here["confirmed_pairs"] = [
            j for j in marks_here["pairs"] if all(expected[i-1]["value"] is not None or i in abstentions
                                                 for i in (2*j-1, 2*j))]
    return results


def reference(rows, prompt, pairs, expected, review):
    system = rows["system"]
    if (rows["files"]["model.safetensors"] != REFERENCE.FILE or rows["instruction"] != prompt
            or system["revision"] != REFERENCE.REV or system["mode"] != "greedy" or system["cap"] != REFERENCE.CAP):
        raise ValueError("Wrong weights, decoder or prompt")
    for r, pair in zip(rows["records"], pairs, strict=True):
        if (r["input"] != capture.reference.digest(pair) or len(r["replies"]) != 2
                or len(r["cuts"]) != 2 or any(type(c) is not bool for c in r["cuts"])
                or r["ns"] != r["first_ns"] + r["final_ns"] or min(r["first_ns"], r["final_ns"]) <= 0):
            raise ValueError("Wrong history")
    result = readings(rows["records"], expected, REFERENCE.decode, review, True)
    result.update({k: v for k, v in rows.items() if k != "records"})
    for position in ("first", "final"):
        result[position] = timing([{"ns": r[position+"_ns"]} for r in rows["records"]])
    return result


def local(mode, rows, schedule, expected, review, index):
    split = mode == "split"
    extract = loss.public_chat.extract
    supported, owners, named, kinds = [], [], [], Counter()
    for i, (r, lines, answer) in enumerate(zip(rows, schedule, expected, strict=True), 1):
        if (r["input"] != capture.reference.digest(lines) or len(r["replies"]) != len(lines)
                or len(r["traces"]) != len(lines) or r["ns"] <= 0):
            raise ValueError("Incomplete history")
        trace = r["traces"][-1]
        if trace:
            if extract(r["replies"][-1]) != trace["total"]:
                raise ValueError("Invalid trace")
            kinds[trace.get("kind", "count")] += 1
            if mode != "removed" and sources(trace, lines, answer, index):
                supported.append(i)
                if answer["owner"]:
                    named.append(i)
                    if trace.get("people") == [answer["owner"].lower()]*2:
                        owners.append(i)
    return dict(**readings(rows, expected, extract, review, split), operands=supported,
                named=named, owners=owners, decisions=dict(kinds))


def grade(data, shared, numeric):
    pairs = trial.pairs()
    expected = labels(pairs, old.pinned("typed_keys.json", KEY))
    if (data["fits"] != typed.PIN or data["inputs"] != trial.INPUT
            or trial.digest(data, shared, numeric) != ORDERED):
        raise ValueError("Transcript changed, obtain a new independent review")
    judged = old.pinned("typed_review.json", REVIEW)
    blinded = trial.anonymous(data, shared, numeric)
    if ([r["id"] for r in judged] != [b["id"] for b in blinded]
            or any(r["value"] is not None and type(r["value"]) is not int for r in judged)):
        raise ValueError("Incomplete or invalid review")
    review = {r["id"]: r["value"] for r in judged}
    result = dict(ordered=ORDERED, inputs=trial.INPUT, weights=typed.PIN, review=REVIEW, keys=KEY,
                  distinct=len(review), setup=data["setup"],
                  shared=reference(shared, REFERENCE.FORMAT, pairs, expected, review),
                  numeric=reference(numeric, REFERENCE.NUMERIC, pairs, expected, review))
    index = loss.noun_facts.load()
    for mode, schedule in capture.schedules(pairs).items():
        group = data["runs"][mode]
        if set(group) != set(trial.READERS):
            raise ValueError("Missing comparison")
        result[mode] = {name: local(mode, rows, schedule, expected, review, index) for name, rows in group.items()}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with trial.plain.offline():
        print(json.dumps(grade(*trial.load(args.directory)), indent=2, sort_keys=True))
