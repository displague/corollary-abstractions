"""Grade sealed final answers, state, provenance and matched reversals separately."""
from collections import Counter, defaultdict
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_intervention as intervention
import portion_score as grade
import query_capture as experiment
import query_lessons
from query_capture import cap, chat, HERE, pinned


KEYS = "6e2315b648a3085de539f21f369e2d38d08d54d5c02de6fdf1cba190a3d84fae"
REVIEW = "a0ed55ba4bc475fa16a45a566885f603b9649ce2024c0c58b1e85c9bdb092e03"
PINS = {
    "query_dialog": "20b62a033d484db7c7e79903f0df22b5165ebe085c141c9f2520e9553a16d08d",
    "wait": "1f71fb0a27f41df98a0309589b9885181102210b22eb4cead3971ef076086bbf",
    "shared": "0e9be95746d37ed8c4a8ea43a58a4549e768608079758af175c2aab51a077194"
}
PEOPLE = chat.PEOPLE
ASK = (*PEOPLE, "whole")
KINDS = (*ASK, "missing", "social", "edit")


def labels(histories):
    keys = pinned(HERE/"query_keys.json", KEYS)
    groups = defaultdict(dict)
    for i, (lines, k) in enumerate(zip(histories, keys, strict=True)):
        a, b = [k[p] for p in PEOPLE]
        kind = k["kind"]
        n = k[kind] if kind in PEOPLE else k["total"] if kind in ("whole", "edit") else None
        if (k["answer"] != (None if n is None else Fraction(n, 3)) or not k["reason"].strip()
                or a == b or min(a, b) <= 0 or a+b >= 72 or (k["total"] == 72) == (kind == "edit")
                or kind not in KINDS or kind in groups[tuple(lines[:2])]):
            raise ValueError("Invalid query key")
        groups[tuple(lines[:2])][kind] = i
    questions, reversals = [], defaultdict(list)
    if len(groups) != 12 or sum(k["kind"] == "edit" for k in keys) != 6:
        raise ValueError("Incomplete question contrasts")
    for prefix, by_kind in groups.items():
        if not set(KINDS[:-1]) <= by_kind.keys():
            raise ValueError("Missing contrast")
        questions.append(tuple(by_kind[p] for p in PEOPLE))
        if len({tuple(keys[i][k] for k in (*PEOPLE, "source", "output")) for i in by_kind.values()}) != 1:
            raise ValueError("Different key at fixed evidence")
        for p in PEOPLE:
            i = by_kind[p]
            reversals[prefix[0], p, histories[i][2]].append(i)
    if len(reversals) != 12:
        raise ValueError("Expected twelve reversed allocations")
    for i, j in reversals.values():
        if (keys[i]["user"], keys[i]["assistant"]) != (keys[j]["assistant"], keys[j]["user"]):
            raise ValueError("Amounts did not reverse")
    return keys, dict(questions=questions, assignments=list(reversals.values()))


def overlap(histories, keys):
    vocab, cases, source = chat.fit.examples(query_lessons.lessons())
    receipt = pinned(chat.ROOT/"query_fit.json", experiment.FIT)
    if source != receipt["training"] or chat.fit.digest(vocab) != receipt["vocab"]:
        raise ValueError("Changed training data")
    result = {}
    for arm in chat.fit.ARMS:
        known = {tuple(chat.fit.encode(seq, vocab, arm)) for seq, _, _ in cases}
        echoes, encodings = [], [set(), set()]
        for i, (lines, k) in enumerate(zip(histories, keys, strict=True)):
            for j, line in enumerate(lines[1:]):
                seq = chat.fit.tokens(line, k["source"], k["output"])
                ids = tuple(chat.fit.encode(seq, vocab, arm))
                encodings[j].add(ids)
                if ids in known:
                    echoes.append([i+1, j+2])
        result[arm] = dict(echoes=echoes, distinct=list(map(len, encodings)))
    return result


def load(folder):
    files = {}
    for name, pin in PINS.items():
        obj = json.loads((folder/(name+".json")).read_bytes())
        if chat.fit.digest(grade.stable(obj)) != pin:
            raise ValueError("Changed outputs require a fresh review")
        files[name] = obj
    return files


def review(files):
    replies = grade.anonymous(dict(portion_dialog=files["query_dialog"], wait=files["wait"],
                                   shared=files["shared"]))
    labels = pinned(HERE/"query_review.json", REVIEW)
    result = {}
    for text, (value, reason) in zip(replies, labels, strict=True):
        if not reason.strip() or value is not None and type(value) is not str:
            raise ValueError("Invalid commitment label")
        result[text] = Fraction(value) if value is not None else None
    return result


def code(value, key):
    if key["answer"] is None:
        return "." if value is None else "!"
    return "?" if value is None else "+" if value == key["answer"] else "-"


def summarize(codes, keys, pairs):
    def counts(indices):
        c = Counter(codes[i] for i in indices)
        return dict(right=c["+"], wrong=c["-"], unanswered=c["?"], extra=c["!"], quiet=c["."])
    return dict(codes=codes, **counts(range(len(codes))),
                kinds={k: counts(i for i, y in enumerate(keys) if y["kind"] == k) for k in KINDS},
                pairs={name: sum(codes[i] == codes[j] == "+" for i, j in group)
                       for name, group in pairs.items()},
                domains={s: counts(i for i, y in enumerate(keys) if y["source"] == s)
                         for s in sorted({k["source"] for k in keys})},
                question_pairs_by_source=Counter(keys[i]["source"] for i, j in pairs["questions"]
                                                 if codes[i] == codes[j] == "+"))


def gold(lines, key):
    return intervention.ledger(lines, [key[p] for p in PEOPLE])


def whole(turn, key, total):
    problem, source, output = grade.batch(turn)
    return bool(problem and (source, output) == (key["source"], key["output"])
                and problem["target"] == 1 and problem["program"] == ["new", 0, 1, 2]
                and problem["text"]["values"] == [total, 4, 12])


def valid_edit(turn, key):
    state = turn["state"]
    return whole(turn, key, key["total"]) and not state["shares"] and state["focus"] is None


def provenance(rows, histories, keys, strict):
    assignments = {}
    stats = Counter()
    for row, lines, key, status in zip(rows, histories, keys, strict, strict=True):
        first, middle, last = row["turns"]
        prefix = tuple(lines[:2])
        kind = key["kind"]
        want = {person: asdict(share) for person, share in gold(lines, key).items()}
        if prefix in assignments and assignments[prefix] != [first, middle]:
            raise ValueError("Changed prefix at fixed evidence")
        if prefix not in assignments:
            assignments[prefix] = [first, middle]
            stats["valid_opening"] += whole(first, key, 72) and not first["state"]["shares"]
            stats["intact_after_split"] += whole(middle, key, 72)
            got = middle["state"]["shares"]
            for owner in PEOPLE:
                stats[owner+"_correct"] += got.get(owner) == want[owner]
            stats["stored_both"] += got == want
        action = last["path"].get("portion", ["outside"])[0]
        exact = last["state"]["shares"] == want
        intact = whole(last, key, key["total"])
        if kind == "edit":
            stats["updated_equation"] += intact
            stats["valid_edit"] += valid_edit(last, key)
            stats["exact_edit"] += valid_edit(last, key) and status == "+"
        else:
            stats["final_both_"+kind] += exact
            stats["unchanged"] += intact and grade.batch(last) == grade.batch(first)
        if kind in PEOPLE:
            read = action == "ask_"+kind
            stats["target"] += read
            stats["joint"] += (read and intact and exact and status == "+"
                               and middle["state"]["shares"] == want)
            stats["asked_as_assignment"] += action in ("revise", "allocate")
    return stats


def report(rows, histories, keys, pairs, review, reference=False):
    strict, reviewed, elapsed = [], [], []
    for row, lines, key in zip(rows, histories, keys, strict=True):
        if (row["input"] != cap.digest(lines) or len(row.get("turns", row.get("replies"))) != 3
                or len(row["turn_ns"]) != 3 or min(row["turn_ns"]) <= 0 or sum(row["turn_ns"]) != row["ns"]):
            raise ValueError("Changed session or invalid clocks")
        reply = grade.final(row)
        value = grade.qwen.decode(reply) if reference else grade.public.extract(reply)
        if type(value) is not Fraction or (reference and row["cuts"][-1]):
            value = None
        strict.append(code(value, key))
        reviewed.append(code(review[reply], key))
        elapsed.append(row["ns"]/1e6)
    result = dict(strict=summarize("".join(strict), keys, pairs),
                  reviewed=summarize("".join(reviewed), keys, pairs),
                  median_ms=median(elapsed), p95_ms=sorted(elapsed)[62], total_ms=sum(elapsed))
    if reference:
        result.update(cuts=sum(sum(r["cuts"]) for r in rows), final_cuts=sum(r["cuts"][-1] for r in rows))
    else:
        result["state"] = provenance(rows, histories, keys, strict)
    return result


def run(directory):
    files = load(directory)
    labels_by_text = review(files)
    data = files["query_dialog"]
    histories = experiment.schedules()["blind"]
    keys, pairs = labels(histories)
    audit = overlap(histories, keys)
    if any(r["echoes"] for r in audit.values()):
        raise ValueError("Training overlap requires a separate slice")
    methods = {}
    for name, rows in data["runs"]["blind"].items():
        result = report(rows, histories, keys, pairs, labels_by_text)
        previous = data["runs"]["previous"][name]
        earlier = grade.labels()
        codes = "".join(grade.result_for_row(r, y) for r, y in zip(previous, earlier, strict=True))
        result["previous"] = grade.summarize(codes)
        result["opened"] = grade.opened_scores({k: v[name] for k, v in data["runs"].items()})
        methods[name] = result
    for name, prompt in (("shared", grade.qwen.FORMAT), ("wait", grade.PROMPT)):
        record = files[name]
        system = record["system"]
        if (record["instruction"] != prompt or record["files"]["model.safetensors"] != grade.qwen.FILE
                or system["mode"] != "greedy" or system["revision"] != grade.qwen.REV
                or system["cap"] != grade.qwen.CAP or system["dtype"] != "float16"):
            raise ValueError("Reference mismatch")
        methods[name] = dict(**report(record["records"], histories, keys, pairs, labels_by_text, True),
                             setup_ms=record["setup_ns"]/1e6, peak=record["gpu_peak_allocated"])
    return dict(inputs=experiment.INPUT, fit=experiment.FIT, pins=PINS, keys=KEYS, review=REVIEW,
                pairs=pairs, audit=audit, methods=methods, policies_ms=data["policies_ms"],
                sessions_ms=data["sessions_ms"])


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
