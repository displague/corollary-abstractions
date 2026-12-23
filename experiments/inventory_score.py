"""Grade captured replies, source membership and blinded numerical readings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import inventory_panels as panels
import inventory_reader as reader
from inventory_loss import classes, noun_facts, public_chat, role_session
from owner_choice import report

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import inventory_reference as fresh, long_reference as reference


KEY = "23635b2713f79f832d0ae656453b97097cbabab0521e4a00714354e5f479bf85"
REVIEW = "b336e772b9458f6b2762eac88089b34b8e7455770c331dbfa7e2d2895f0aefb8"
ORDERED = "d83f6fe14fbab15e0f575d67438acb5fd668c3f39a3306db6c4da9a1d1be7e63"


def code(reply):
    return sha256(reply.encode()).hexdigest()


def captures(data, shared, numeric):
    """Bind the review to the original ordered replies and evidence, excluding clocks."""
    def answers(rows):
        return [{k: v for k, v in r.items() if k != "ns"} for r in rows]

    ordered = [{m: [{k: answers(rows) for k, rows in v["sessions"].items()}, v["traces"]]
                for m, v in data["runs"].items()},
               answers(shared["records"]), answers(numeric["records"])]
    return code(json.dumps(ordered, sort_keys=True))


def blind(capture, references):
    answers = {s["replies"][-1] for run in capture["runs"].values()
               for rows in run["sessions"].values() for s in rows}
    answers.update(s["reply"] for ref in references for s in ref["records"] if not s["cut"])
    return [{"id": code(text), "answer": text} for text in sorted(answers, key=code)]


def pinned(filename, pin):
    text = Path(__file__).with_name(filename).read_text(encoding="utf8")
    if code(text) != pin:
        raise ValueError("Changed inventory label")
    return json.loads(text)


def labels(rows, keys):
    answers, expected = [], []
    for row, key in zip(rows, keys, strict=True):
        if key["id"] != row["id"] or len(row["questions"]) != len(key["answers"]):
            raise ValueError("Unmatched key")
        answers.extend(key["answers"])
        if key["id"] > 16:
            if key["answers"] != ([None] if key["id"] < 24 else [7]):
                raise ValueError("Wrong control")
            continue
        words = reader.tokens(row["scene"])
        indices = [i for i, w in enumerate(words) if reader.number(w) is not None]
        groups = []
        for i, (n, item, slot) in zip(indices, key["items"], strict=True):
            names = tuple(item.split())
            if (not names or type(n) is not int or reader.number(words[i]) != n or
                    words[i+1:i+1+len(names)] != names or type(slot) is not int or slot not in (0, 1)):
                raise ValueError("Incorrect mention")
            groups.append([n, item])
        if len(set(key["answers"])) != 2 or len(set(key["targets"])) != 2:
            raise ValueError("Uninformative question contrast")
        for j, (target, answer, query) in enumerate(zip(key["targets"], key["answers"],
                                                      row["questions"], strict=True)):
            included = [slot == j for _, _, slot in key["items"]]
            if (not 2 <= sum(included) <= 4 or target not in query.lower() or type(answer) is not int
                    or sum(n for n, _, slot in key["items"] if slot == j) != answer):
                raise ValueError("Inconsistent category total")
            expected.append(dict(proposal=[target, groups], included=included))
    if len(answers) != 40 or len(expected) != 32:
        raise ValueError("Incomplete challenge")
    return answers, expected


def summarize(values, truth):
    if len(values) != 40 or len(truth) != 40:
        raise ValueError("Expected both controls and questions")
    codes = "".join("?" if v in (None, "unknown") else "+" if v == y else "-"
                    for v, y in zip(values[:32], truth[:32], strict=True))
    return dict(right=codes.count("+"), wrong=codes.count("-"), unscored=codes.count("?"),
                both=sum(codes[i:i+2] == "++" for i in range(0, 32, 2)), codes=codes,
                control_commitments=sum(v not in (None, "unknown") for v in values[32:39]),
                arithmetic=values[-1] == truth[-1])


def evidence(histories, values, truth, expected):
    marks = []
    for trace, actual, answer, target in zip(histories[:32], values[:32], truth[:32], expected, strict=True):
        matched = trace[-1] == target
        marks.append("+" if matched and actual == answer else "-" if actual == answer else "?")
    return dict(exact=marks.count("+"), coincidental=marks.count("-"),
                pairs=sum(marks[i:i+2] == ["+", "+"] for i in range(0, 32, 2)),
                codes="".join(marks))


def review_values(answers, readings):
    return [readings[code(a)] for a in answers]


def chat(data, truth, expected, readings):
    panels_set = {"plain", *panels.ARMS, "torch"}
    if (data["inputs"] != fresh.INPUTS or data["receipts"] != panels.PINS or
            set(data["runs"]) != {"single", "split"} or set(data["checks"]) != set(panels.ARMS)):
        raise ValueError("Wrong input or checkpoint")
    result = {}
    for mode, group in data["runs"].items():
        runs, traces = group["sessions"], group["traces"]
        size = 1 if mode == "single" else 2
        if set(runs) != panels_set or set(traces) != panels_set-{"plain"}:
            raise ValueError("Missing method")
        result[mode] = {}
        for name, sessions in runs.items():
            if any(len(s["replies"]) != size or type(s["ns"]) is not int or s["ns"] <= 0 for s in sessions):
                raise ValueError("Incomplete session")
            answers = [s["replies"][-1] for s in sessions]
            values = [public_chat.extract(a) for a in answers]
            row = dict(strict=summarize(values, truth), timing=report.timing(sessions),
                       reviewed=summarize(review_values(answers, readings), truth),
                       transcript=role_session._digest([(s["replies"], s["basis"]) for s in sessions]))
            if name in traces:
                history = traces[name]
                if len(history) != 40 or any(len(t) != size for t in history):
                    raise ValueError("Incomplete evidence")
                row["evidence"] = evidence(history, values, truth, expected)
                row["history"] = role_session._digest(history)
            result[mode][name] = row
        if dict(result[mode]["torch"], timing=None) != dict(result[mode][panels.fit.SELECTED], timing=None):
            raise ValueError("Different Torch and Rust scores")
    return result


def qwen(record, prompt, truth, readings):
    rows = record["records"]
    system = record["system"]
    if (record["inputs"] != fresh.INPUTS or record["instruction"] != prompt
            or record["files"]["model.safetensors"] != reference.FILE
            or system["revision"] != reference.REV or system["cap"] != reference.CAP
            or system["mode"] != "greedy" or len(rows) != 40 or
            any(type(r["cut"]) is not bool or type(r["ns"]) is not int or r["ns"] <= 0 for r in rows)):
        raise ValueError("Unexpected reference run")
    strict = [None if r["cut"] else reference.decode(r["reply"]) for r in rows]
    reviewed = [None if r["cut"] else readings[code(r["reply"])] for r in rows]
    return dict(**{k: v for k, v in record.items() if k != "records"},
                strict=summarize(strict, truth), reviewed=summarize(reviewed, truth),
                timing=report.timing(rows), cuts=sum(r["cut"] for r in rows),
                booleans=sum(x in ("true", "false") for x in strict),
                transcript=role_session._digest([(r["reply"], r["cut"]) for r in rows]))


def lesson_audit(arm):
    """Check the representations seen by the model, including decoder conflicts."""
    rows = list(panels.fit.examples(arm))
    counts = Counter(w for words, _, _ in rows for w in words if reader.number(w) is None)
    vocab = {w: i for i, w in enumerate(sorted(w for w in counts if counts[w] > 1), 3)}
    train = [words for words, _, _ in rows]
    held = [reader.tokens(" ".join(pair)) for pair in fresh.schedule()]
    seen = set(train)
    codes = set(map(tuple, reader.inputs(train, vocab, False).tolist()))
    conflicts = [(w, y) for w, y, tags in rows if reader.decode(w, tags) is None]
    return dict(exact_overlap=sum(w in seen for w in held),
                encoded_overlap=sum(tuple(ids) in codes for ids in reader.inputs(held, vocab, False).tolist()),
                invalid_labels=len(conflicts), unusable_positives=sum(y for _, y in conflicts))


def run(data, shared, numeric):
    if captures(data, shared, numeric) != ORDERED:
        raise ValueError("Different ordered outcomes require separate review")
    rows = fresh.rows()
    truth, expected = labels(rows, pinned("inventory_context_keys.json", KEY))
    annotations = pinned("inventory_context_review.json", REVIEW)
    if ([s["id"] for s in annotations] != [s["id"] for s in blind(data, (shared, numeric))]
            or any(s["value"] is not None and type(s["value"]) is not int for s in annotations)):
        raise ValueError("Review does not cover these replies")
    readings = {s["id"]: s["value"] for s in annotations}
    index = noun_facts.load()
    supplied = []
    for target in expected:
        counted = classes.count(target["proposal"], index)
        supplied.append(None if counted is None else counted.total)
    cheap = [sum(n for n, _ in d["proposal"][1]) for d in expected]
    return dict(inputs=fresh.INPUTS, key=KEY, review=REVIEW, receipts=panels.PINS,
                lessons={arm: lesson_audit(arm) for arm in panels.fit.ARMS},
                checks=data["checks"], setup=data["setup"], chat=chat(data, truth, expected, readings),
                shared=qwen(shared, reference.FORMAT, truth, readings),
                numeric=qwen(numeric, reference.NUMERIC, truth, readings),
                sum_codes=summarize(cheap+[None]*8, truth)["codes"],
                supplied_codes=summarize(supplied+[None]*8, truth)["codes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("capture", "shared", "numeric"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(*(json.loads(f.read_bytes()) for f in (args.capture, args.shared, args.numeric))),
                     indent=2, sort_keys=True))
