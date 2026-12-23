"""Score unseen owners against sealed numerical replies and exact source positions."""
from collections import Counter, defaultdict
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import people_capture as capture
import clause_score as earlier
from clause_score import chat, g, HERE, pinned, query_score, opening, intact, prior, ledger


KEYS = "3e1581338352b7a6486e8a080ed0f687c39e27fec24e2711011292945d0b3aef"
REVIEW = "b763d6023fc7c1dc5cca40b19d9408315a3117ddf594bc5022e5290998eea7b0"
DIALOG = "771128f76202bf7fb895a88d212e71588c40a12afbede4a86f66b8feaeb30743"
REFERENCE = "dbb74e8fe98c90f11e691fb74d78f6eb7c14d66082672e9d7c771fadba5a7b9d"
KINDS = ("person", "whole", "edit", "mentioned", "absent")
OTHERS = KINDS[1:]


def shares(lines, key):
    return ledger(lines, key["shares"].values(), people=("named:"+w for w in key["shares"]))


def roster(lines, key):
    names = {*key["shares"], key["observer"]}
    return tuple(dict.fromkeys(w for w in re.findall(r"[a-z]+", lines[1].casefold()) if w in names))


def labels(histories):
    keys = pinned(HERE/"people_keys.json", KEYS)
    groups = defaultdict(lambda: defaultdict(dict))
    for i, (lines, k) in enumerate(zip(histories, keys, strict=True)):
        problem = opening(lines, k)
        total = problem.text.values[problem.source]
        kind, target = k["kind"], k["target"]
        amounts = k["shares"]
        order = roster(lines, k)
        code = target if kind == "person" else kind
        n = amounts.get(target) if target else k["total"]
        answer = problem.compute(n)[0] if n is not None else None
        if (kind not in KINDS or code in groups[lines[0]][lines[1]]
                or not k["reason"].strip() or k["answer"] != answer
                or (kind == "edit") != (k["total"] != total)
                or sum(amounts.values()) != total or len(set(amounts.values())) != 2
                or len(amounts) != 2 or len(order) != 3
                or (target is None) != (kind in ("whole", "edit"))
                or (target in amounts) != (kind == "person")
                or (target == k["observer"]) != (kind == "mentioned")
                or (target and target not in re.findall(r"[a-z]+", lines[2].casefold()))):
            raise ValueError(f"Invalid key at {i+1}")
        shares(lines, k)
        groups[lines[0]][lines[1]][code] = i
    if len(groups) != 6:
        raise ValueError("Expected six openings")
    pairs = []
    for messages in groups.values():
        if len(messages) != 2:
            raise ValueError("Expected two assignments")
        a, b = messages.values()
        x, y = a["whole"], b["whole"]
        owners = keys[x]["shares"]
        if (set(a) != {*owners, *OTHERS} or set(b) != set(a)
                or chat.parse(histories[x][1]).values != chat.parse(histories[y][1]).values
                or roster(histories[x], keys[x]) != roster(histories[y], keys[y])
                or set(owners) != set(keys[y]["shares"])
                or any(owners[k] == keys[y]["shares"][k] for k in owners)
                or any(histories[a[k]][2] != histories[b[k]][2] for k in a)):
            raise ValueError("Unpaired contrast")
        for part in (a, b):
            for field in ("shares", "observer", "i", "j", "d", "t", "source", "output"):
                if any(keys[i][field] != keys[part["whole"]][field] for i in part.values()):
                    raise ValueError("Different prefix key")
        pairs.append((a, b))
    return keys, pairs


def summarize(codes, keys, pairs):
    def counts(indices):
        c = Counter(codes[i] for i in indices)
        return dict(right=c["+"], wrong=c["-"], unanswered=c["?"], extra=c["!"], quiet=c["."])
    people = [[part[k] for part in group for k in part.keys()-set(OTHERS)] for group in pairs]
    return dict(codes=codes, **counts(range(len(codes))),
                kinds={k: counts(i for i, key in enumerate(keys) if key["kind"] == k) for k in KINDS},
                personal=counts(i for p in people for i in p),
                personal_reversals=sum(all(codes[i] == "+" for i in p) for p in people),
                assignment_pairs=sum(codes[a[k]] == codes[b[k]] == "+" for a, b in pairs for k in a.keys()-set(OTHERS)),
                complete=sum(all(codes[j] == ("." if k in ("mentioned", "absent") else "+") for k, j in p.items())
                             for pair in pairs for p in pair))


def proof(rows, histories, keys, pairs, codes):
    stats = Counter()
    for pair in pairs:
        complete = True
        for part in pair:
            j = part["whole"]
            key, lines = keys[j], histories[j]
            first, split = rows[j]["turns"][:2]
            if any(rows[i]["turns"][:2] != [first, split] for i in part.values()):
                raise ValueError("Answers changed an earlier assignment")
            problem = opening(lines, key)
            want = {k: asdict(v) for k, v in shares(lines, key).items()}
            opened = intact(first, problem)
            stored = split["state"]["shares"] == want
            ready = opened and stored and intact(split, problem)
            stats["prefixes"] += 1
            stats["opening"] += opened
            stats["stored"] += stored
            stats["ready"] += ready
            stats["changed_whole"] += opened and not intact(split, problem)
            for name in key["shares"]:
                i = part[name]
                owner = "named:"+name
                turn = rows[i]["turns"][-1]
                state = turn["state"]
                asked = turn["path"].get("portion", [None])[0] == "ask_"+owner
                exact = (codes[i] == "+" and ready and asked and intact(turn, problem)
                         and state["focus"] == owner and state["shares"] == want)
                stats["asked"] += asked
                stats["exact"] += exact
                complete = complete and exact
            i = part["edit"]
            edited = problem.edited(problem.source, keys[i]["total"])
            final = rows[i]["turns"][-1]
            stats["exact_edit"] += (opened and codes[i] == "+" and intact(final, edited)
                                    and not final["state"]["shares"] and final["state"]["focus"] is None)
        stats["reversals"] += complete
    return stats


def retention(runs, groups):
    names = ("plain", "base", "previous", *capture.ARMS, "merged")
    kept = earlier.retention({k: v for k, v in runs.items() if k != "clauses"}, groups, names=names)
    cases = groups["clauses"]
    keys, _ = earlier.labels(cases)
    for name, result in kept.items():
        rows = runs["clauses"][name]
        if [r["input"] for r in rows] != list(map(g.capture.digest, cases)):
            raise ValueError("Different clauses")
        values = [prior.legal_score.number(g.public.extract(g.final(row))) for row in rows]
        result["clauses"] = "".join(query_score.code(v, k) for v, k in zip(values, keys, strict=True))
    return kept


def run(directory):
    dialog, ref = [json.loads((directory/(name+".json")).read_bytes())
                   for name in ("people_dialog", "people_reference")]
    if (dialog["inputs"] != capture.people_reference.INPUT or dialog["fit"] != capture.FIT
            or dialog["previous"] != capture.prior.FIT or ref["inputs"] != dialog["inputs"]
            or capture.fit.prior.digest(g.stable(dialog)) != DIALOG
            or capture.fit.prior.digest(g.stable(ref)) != REFERENCE):
        raise ValueError("Different captures require new review")
    system = ref["system"]
    if (system["mode"] != "greedy" or system["cap"] != g.qwen.CAP
            or system["revision"] != g.qwen.REV or system["dtype"] != "float16"
            or ref["files"]["model.safetensors"] != g.qwen.FILE
            or ref["instructions"] != prior.cap.plan_reference.history.PROMPTS):
        raise ValueError("Different reference")
    groups = capture.schedules()
    histories = groups["blind"]
    keys, pairs = labels(histories)
    methods = {**dialog["runs"]["blind"], **ref["records"]}
    review = {}
    for text, (v, why) in zip(prior.anonymous(methods), pinned(HERE/"people_review.json", REVIEW), strict=True):
        if not why.strip() or v is not None and type(v) is not str:
            raise ValueError("Invalid annotation")
        review[text] = None if v is None else Fraction(v)
    results = {name: earlier.evaluate(rows, histories, keys, pairs, review, name in ref["records"],
                                    summary=summarize, evidence=proof)
               for name, rows in methods.items()}
    return dict(dialog=DIALOG, reference=REFERENCE, keys=KEYS, review=REVIEW, fit=capture.FIT,
                methods=results, earlier=retention(dialog["runs"], groups),
                policies_ms=dialog["policies_ms"], sessions_ms=dialog["sessions_ms"],
                setup_ms=ref["setup_ns"]/1e6, gpu_peak_allocated=ref["gpu_peak_allocated"])


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
