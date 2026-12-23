"""Score ordered, independently captured sessions from COUNT-SOURCE.md."""
import argparse
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import count_source_capture as capture
from count_source_capture import loss, panels, reference, source
import inventory_score as old
from owner_choice.report import timing


BASE = Path(__file__).resolve().parent
INPUT = "f1d26fa5451307beae7ee0cadae5589c0035cda6a3e651405ba1b239038efeff"
KEY = "472d67810c1496a1c74579a3f9c37c20140cd89144b1b004aa63f6c75a1fc963"
REVIEW = "58342dbb40ec84966d4c8285af693c1770559ffe23eb95db4686277f71048821"
READERS = {"plain", "torch", *source.ARMS}
ORDERED = "e363bac9b7328ca55d847d741f176882fafb9c6bcb822155b845247bdacb44b8"
VISIBLE = "3a2f504e792f53e7db7df23c15fad3ce509944dad9ebf670d238edf6dc0f6dc8"


def blind(data, qwen):
    replies = {reply for group in data["runs"].values() for rows in group.values()
               for row in rows for reply in row["replies"]}
    replies.update(reply for row in qwen["records"]
                   for reply, cut in zip(row["replies"], row["cuts"], strict=True) if not cut)
    return [dict(id=old.code(s), answer=s) for s in sorted(replies, key=old.code)]


def key(rows, keys):
    """Verify ordered counted spans and category assignments before grading."""
    truth, expected = [], []
    for row, k in zip(rows, keys, strict=True):
        if row["id"] != k["id"]:
            raise ValueError("Unmatched scene")
        if k["id"] > 12:
            if k["answers"] != [None] or not k["reason"].strip():
                raise ValueError("Expected unresolved question")
            truth.append(None)
            continue
        words = source.reader.tokens(row["scene"])
        start = 0
        items = []
        for n, name, slot in k["items"]:
            noun = tuple(name.split())
            if type(n) is not int or n < 1 or type(slot) is not int or slot not in (0, 1) or not noun:
                raise ValueError("Bad count or category")
            for i in range(start, len(words)):
                if source.reader.number(words[i]) == n and words[i+1:i+1+len(noun)] == noun:
                    items.append([n, name])
                    start = i+1+len(noun)
                    break
                if source.reader.number(words[i]) is not None and words[i] not in source.ARTICLES:
                    raise ValueError("Unassigned count")
            else:
                raise ValueError("No such count")
        if (any(source.reader.number(w) is not None and w not in source.ARTICLES for w in words[start:])
                or len(set(k["answers"])) != 2 or len(set(k["targets"])) != 2):
            raise ValueError("Omitted amount or noncontrast")
        for j, (q, target, answer) in enumerate(zip(row["questions"], k["targets"], k["answers"], strict=True)):
            included = [slot == j for _, _, slot in k["items"]]
            if (type(answer) is not int or target not in q.lower() or not 2 <= sum(included) <= 4
                    or answer != sum(n for n, _, slot in k["items"] if slot == j)):
                raise ValueError("Bad contrast")
            truth.append(answer)
            expected.append(dict(proposal=[target, items], included=included))
    if len(truth) != 36 or len(expected) != 24:
        raise ValueError("Incomplete set")
    return truth, expected


def marks(values, truth, n):
    if len(values) != len(truth):
        raise ValueError("Missing sessions")
    codes = "".join("?" if v in (None, "unknown") else "+" if v == y else "-"
                    for v, y in zip(values[:n], truth[:n], strict=True))
    controls = [i for i in range(n, len(truth)) if truth[i] is None and values[i] not in (None, "unknown")]
    return dict(right=codes.count("+"), wrong=codes.count("-"), unscored=codes.count("?"),
                pairs=sum(codes[i:i+2] == "++" for i in range(0, n, 2)), codes=codes,
                unsupported=[i-n//2+1 for i in controls],
                arithmetic=values[-1] == truth[-1] if truth[-1] is not None else None)


def trace_match(trace, lines, expected, index):
    if not trace or not expected:
        return False
    category, items = expected["proposal"]
    return (trace["prior"] is (len(lines) == 2) and trace["source"] == lines[0]
            and trace["target"] == category and [p[:2] for p in trace["parts"]] == items
            and [bool(p[2]) for p in trace["parts"]] == expected["included"]
            and all(list(index.path(item, category)) == path for _, item, path in trace["parts"]))


def ceiling(expected, index):
    """Can the exact desired phrases and inclusions even be represented?"""
    failures = []
    for row in expected:
        target, items = row["proposal"]
        spans = [target, *(s for _, s in items)]
        if any(len(s.split()) > 3 for s in spans):
            failures.append("width")
        elif not all(index.known(s) for s in spans):
            failures.append("missing")
        elif [bool(index.path(s, target)) for _, s in items] != row["included"]:
            failures.append("membership")
        else:
            failures.append("allowed")
    return dict(by_question=failures, allowed=failures.count("allowed"),
                pairs=sum(failures[i:i+2] == ["allowed"]*2 for i in range(0, len(failures), 2)))


def checked(data, pairs, truth, expected, index, readings=None):
    if data["fits"] != panels.PINS["masked"] or set(data["runs"]) != {"split", "joined", "removed"}:
        raise ValueError("Expected the frozen masked ablations")
    result = {}
    n = len(expected)
    for mode, schedule in capture.schedules(pairs).items():
        runs = data["runs"][mode]
        if set(runs) != READERS:
            raise ValueError("Incomplete control")
        capture.equal_runs(runs["selected"], runs["torch"])
        table = {}
        for name, sessions in runs.items():
            values, sources, first = [], [], []
            for i, (s, lines) in enumerate(zip(sessions, schedule, strict=True)):
                if (s["input"] != reference.digest(lines) or len(s["replies"]) != len(lines)
                        or len(s["traces"]) != len(lines) or type(s["ns"]) is not int or s["ns"] <= 0):
                    raise ValueError("Changed turn order or incomplete session")
                if len(lines) == 2 and loss.public_chat.extract(s["replies"][0]) is not None:
                    first.append(i+1)
                value = loss.public_chat.extract(s["replies"][-1])
                values.append(value)
                event = s["traces"][-1]
                if event and (event["total"] != value or event["source"] not in s["basis"]):
                    raise ValueError("Trace does not explain the reply")
                if i < n:
                    sources.append(mode != "removed" and value == truth[i]
                                   and trace_match(event, lines, expected[i], index))
            code = "".join("+" if t else "." for t in sources)
            row = dict(strict=marks(values, truth, n), supported=sum(sources), evidence=code,
                       supported_pairs=sum(code[j:j+2] == "++" for j in range(0, n, 2)),
                       first_numbers=first, timing=timing(sessions),
                       digest=loss.role_session._digest([dict(s, ns=None) for s in sessions]))
            for label, mapping in (readings or {}).items():
                row[label] = marks([mapping[old.code(s["replies"][-1])] for s in sessions], truth, n)
                if mode == "split":
                    row[label+"_first"] = sum(mapping[old.code(s["replies"][0])] is not None
                                              for s in sessions)
            table[name] = row
        result[mode] = table
    return dict(**result, setup=data["setup"], usage=data["usage"], ceiling=ceiling(expected, index),
                sum_control=marks([sum(v for v, _ in e["proposal"][1]) for e in expected]
                                  + [None]*(len(truth)-n), truth, n))


def ref_score(qwen, pairs, truth, readings):
    ref = reference.reference
    if (qwen["files"]["model.safetensors"] != ref.FILE or qwen["instruction"] != ref.FORMAT
            or qwen["system"]["revision"] != ref.REV or qwen["system"]["mode"] != "greedy"
            or qwen["system"]["cap"] != ref.CAP):
        raise ValueError("Wrong reference or prompt")
    records = qwen["records"]
    for row, pair in zip(records, pairs, strict=True):
        if (row["input"] != reference.digest(pair) or len(row["replies"]) != 2
                or len(row["cuts"]) != 2 or any(type(c) is not bool for c in row["cuts"])
                or row["first_ns"]+row["final_ns"] != row["ns"] or min(row["first_ns"], row["final_ns"]) <= 0):
            raise ValueError("Invalid reference history")
    def responses(position, extract):
        return [None if r["cuts"][position] else extract(r["replies"][position]) for r in records]

    result = dict(**{k: v for k, v in qwen.items() if k != "records"}, timing=timing(records),
                  cuts=[sum(r["cuts"][i] for r in records) for i in (0, 1)],
                  strict=marks(responses(1, ref.decode), truth, 24),
                  first_numbers=[i for i, v in enumerate(responses(0, ref.decode), 1)
                                 if v not in (None, "unknown")],
                  digest=loss.role_session._digest([(r["input"], r["replies"], r["cuts"]) for r in records]))
    for label, mapping in readings.items():
        def reviewed(text):
            return mapping[old.code(text)]

        result[label] = marks(responses(1, reviewed), truth, 24)
        result[label+"_first"] = sum(v is not None for v in responses(0, reviewed))
    return result


def grade(opened, fresh, qwen):
    earlier = old.fresh.schedule()
    prior = old.labels(old.fresh.rows(), old.pinned("inventory_context_keys.json", old.KEY))
    rows = old.pinned("count_source_blind.json", INPUT)
    pairs = capture.pairs(BASE/"count_source_blind.json")
    truth, expected = key(rows, old.pinned("count_source_keys.json", KEY))
    readings = {}
    for label, filename, pin in (("reviewed", "count_source_review.json", REVIEW),
                                 ("visible", "count_source_visible.json", VISIBLE)):
        review = old.pinned(filename, pin)
        if ([k["id"] for k in review] != [a["id"] for a in blind(fresh, qwen)]
                or any(r["value"] is not None and type(r["value"]) is not int for r in review)):
            raise ValueError("Replies need separate review")
        readings[label] = {r["id"]: r["value"] for r in review}
    index = loss.noun_facts.load()
    training = {w for w, _, _ in panels.fit.examples("masked")}
    def inputs(rows):
        return set(map(tuple, source.reader.inputs(rows, models[0].vocab, False).tolist()))

    models = panels.load("masked")
    held = [source.reader.tokens(" ".join(pair)) for pair in pairs]
    result = dict(inputs=INPUT, key=KEY, review=REVIEW, visible=VISIBLE, fits=panels.PINS["masked"],
                  training_overlap=sum(w in training for w in held),
                  encoded_overlap=len(inputs(training) & inputs(held)), prior_overlap=len(set(earlier) & set(pairs)),
                  opened=checked(opened, earlier, *prior, index),
                  fresh=checked(fresh, pairs, truth, expected, index, readings),
                  qwen=ref_score(qwen, pairs, truth, readings))
    ordered = [[k, m, a, v["digest"]] for k in ("opened", "fresh")
               for m in ("split", "joined", "removed") for a, v in sorted(result[k][m].items())]
    if loss.role_session._digest(ordered+[result["qwen"]["digest"]]) != ORDERED:
        raise ValueError("Ordered transcript or evidence changed, review separately")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("opened", type=Path)
    parser.add_argument("fresh", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    captures = [json.loads(f.read_bytes()) for f in (args.opened, args.fresh, args.reference)]
    output = blind(*captures[1:]) if args.blind else grade(*captures)
    print(json.dumps(output, indent=2, sort_keys=True))
