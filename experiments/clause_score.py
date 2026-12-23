"""Sealed triples. Distinguish selecting the right person from storing both amounts."""
from collections import Counter, defaultdict
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import clause_capture as capture
import plan_score as prior
from plan_score import chat, g, HERE, pinned, query_score
from portion_intervention import ledger


KEYS = "2403c2c7bb8243f81b5acc981059785085a7fa02cdcc04908a80f07eeb6fd3e5"
REVIEW = "1520e416a94e037bd500ea6bc30c6819d6de996545e15386c2ff6713a6348e64"
DIALOG = "a17ec43342d6a37227db2408527b84dccf8eb6e2e7d28e9302a02b2a185e6a27"
REFERENCE = "95449ec228cfca29cbda2eca4251136e8b1f6f7de31681bc44e56242c3ac1804"
PEOPLE = chat.prior.PEOPLE
KINDS = (*PEOPLE, "whole", "edit", "missing")


def opening(lines, k):
    text = chat.parse(lines[0])
    i, j, d, t = (k[name] for name in ("i", "j", "d", "t"))
    if not chat.model.accepts(text) or ("ratio", i, j, d, t) not in chat.model.plans(len(text.values)):
        raise ValueError("Invalid opening")
    return chat.Problem(text, ("new", i, j, d), t)


def shares(lines, key):
    return ledger(lines, [key[p] for p in PEOPLE])


def labels(histories):
    keys = pinned(HERE/"clauses_keys.json", KEYS)
    groups = defaultdict(lambda: defaultdict(dict))
    for i, (lines, k) in enumerate(zip(histories, keys, strict=True)):
        problem = opening(lines, k)
        total = problem.text.values[problem.source]
        kind = k["kind"]
        who = k[kind] if kind in PEOPLE else k["total"]
        answer = None if kind == "missing" else problem.compute(who)[0]
        if (kind not in KINDS or kind in groups[lines[0]][lines[1]]
                or not k["reason"].strip() or k["answer"] != answer
                or (kind == "edit") != (k["total"] != total)
                or k["user"]+k["assistant"] != total
                or k["user"] == k["assistant"] or k["explicit"] not in (0, 1, 2)):
            raise ValueError(f"Invalid key at {i+1}")
        shares(lines, k)
        groups[lines[0]][lines[1]][kind] = i
    if len(groups) != 6:
        raise ValueError("Expected six openings")
    pairs = []
    for messages in groups.values():
        if len(messages) != 2:
            raise ValueError("Expected two assignments")
        a, b = messages.values()
        if (set(a) != set(KINDS) or set(b) != set(KINDS)
                or chat.parse(histories[a["user"]][1]).values != chat.parse(histories[b["user"]][1]).values):
            raise ValueError("Changed literal positions or incomplete pair")
        for pair in (a, b):
            if len({tuple(keys[i][k] for k in ("user", "assistant", "i", "j", "d", "t", "explicit"))
                    for i in pair.values()}) != 1:
                raise ValueError("Different prefix key")
        for kind in KINDS:
            i, j = a[kind], b[kind]
            if (histories[i][2] != histories[j][2] or keys[i]["user"] != keys[j]["assistant"]
                    or keys[i]["assistant"] != keys[j]["user"]):
                raise ValueError("Unpaired contrast")
        pairs.append((a, b))
    return keys, pairs


def summarize(codes, keys, pairs):
    def counts(indices):
        c = Counter(codes[i] for i in indices)
        return dict(right=c["+"], wrong=c["-"], unanswered=c["?"], extra=c["!"], quiet=c["."])
    people = [[part[k] for part in group for k in PEOPLE] for group in pairs]
    return dict(codes=codes, **counts(range(len(codes))),
                kinds={k: counts(i for i, key in enumerate(keys) if key["kind"] == k) for k in KINDS},
                personal=counts(i for p in people for i in p),
                personal_reversals=sum(all(codes[i] == "+" for i in p) for p in people),
                assignment_pairs=sum(codes[a[k]] == codes[b[k]] == "+" for a, b in pairs for k in PEOPLE),
                complete=sum(all(codes[j] == ("." if k == "missing" else "+") for k, j in p.items())
                             for pair in pairs for p in pair))


def intact(turn, problem):
    p, source, output = g.batch(turn)
    return (p == json.loads(json.dumps(asdict(problem))) and source == problem.text.unit(problem.source)
            and output == problem.text.unit(problem.target))


def proof(rows, histories, keys, pairs, codes):
    stats = Counter()
    units = {i: Counter() for i in range(3)}
    for pair in pairs:
        complete = True
        for part in pair:
            j = part["user"]
            key, lines = keys[j], histories[j]
            first, split = rows[j]["turns"][:2]
            if any(rows[i]["turns"][:2] != [first, split] for i in part.values()):
                raise ValueError("Answers changed an earlier assignment")
            problem = opening(lines, key)
            want = {k: asdict(v) for k, v in shares(lines, key).items()}
            opened = intact(first, problem)
            stored = split["state"]["shares"] == want
            ready = opened and stored and intact(split, problem)
            for table in (stats, units[key["explicit"]]):
                table["prefixes"] += 1
                table["opening"] += opened
                table["stored"] += stored
                table["ready"] += ready
                table["changed_whole"] += opened and not intact(split, problem)
            for owner in PEOPLE:
                i = part[owner]
                turn = rows[i]["turns"][-1]
                state = turn["state"]
                asked = turn["path"].get("portion", [None])[0] == "ask_"+owner
                exact = (codes[i] == "+" and ready and asked and intact(turn, problem)
                         and state["focus"] == owner and state["shares"] == want)
                stats["asked"] += asked
                stats["exact"] += exact
                units[key["explicit"]]["exact"] += exact
                complete = complete and exact
            i = part["edit"]
            edited = problem.edited(problem.source, keys[i]["total"])
            final = rows[i]["turns"][-1]
            stats["exact_edit"] += (opened and codes[i] == "+" and intact(final, edited)
                                    and not final["state"]["shares"] and final["state"]["focus"] is None)
        stats["reversals"] += complete
    return dict(overall=stats, explicit=units)


def evaluate(rows, histories, keys, pairs, review, reference, *, summary=summarize, evidence=proof):
    strict, reviewed, elapsed = [], [], []
    for lines, k, row in zip(histories, keys, rows, strict=True):
        if (row["input"] != g.capture.digest(lines) or len(row["turn_ns"]) != 3
                or len(row["replies" if reference else "turns"]) != 3
                or min(row["turn_ns"]) <= 0 or sum(row["turn_ns"]) != row["ns"]):
            raise ValueError("Misaligned histories")
        reply = g.final(row)
        n = g.qwen.decode(reply) if reference else g.public.extract(reply)
        if type(n) is not Fraction or (reference and row["cuts"][-1]):
            n = None
        strict.append(query_score.code(n, k))
        reviewed.append(query_score.code(review[reply], k))
        elapsed.append(row["ns"]/1e6)
    result = dict(strict=summary("".join(strict), keys, pairs),
                  reviewed=summary("".join(reviewed), keys, pairs),
                  total_ms=sum(elapsed), median_ms=median(elapsed),
                  p95_ms=sorted(elapsed)[(95*len(elapsed)-1)//100])
    if reference:
        result.update(cuts=sum(sum(r["cuts"]) for r in rows), final_cuts=sum(r["cuts"][-1] for r in rows))
    else:
        result["state"] = evidence(rows, histories, keys, pairs, strict)
    return result


def retention(runs, groups, *, names=("plain", "base", "previous", *capture.ARMS)):
    # These are opened reuse sets. Keep blind scoring and retention denominators separate.
    old = {k: v for k, v in runs.items() if k not in ("plans", "blind")}
    prior_runs = prior.prior_results(old, groups, names)
    cases = groups["plans"]
    keys, _ = prior.labels(cases)
    for name, result in prior_runs.items():
        rows = runs["plans"][name]
        if [r["input"] for r in rows] != list(map(g.capture.digest, cases)):
            raise ValueError("Different plans")
        values = [prior.legal_score.number(g.public.extract(g.final(row))) for row in rows]
        result["plans"] = "".join(query_score.code(v, k) for v, k in zip(values, keys, strict=True))
    return prior_runs


def run(directory):
    dialog, ref = [json.loads((directory/(name+".json")).read_bytes())
                   for name in ("clause_dialog", "clause_reference")]
    if (dialog["inputs"] != capture.clause_reference.INPUT or dialog["fit"] != capture.FIT
            or dialog["previous"] != capture.prior.FIT or ref["inputs"] != dialog["inputs"]
            or capture.fit.digest(g.stable(dialog)) != DIALOG
            or capture.fit.digest(g.stable(ref)) != REFERENCE):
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
    for text, (v, why) in zip(prior.anonymous(methods), pinned(HERE/"clauses_review.json", REVIEW), strict=True):
        if not why.strip() or v is not None and type(v) is not str:
            raise ValueError("Invalid annotation")
        review[text] = None if v is None else Fraction(v)
    results = {name: evaluate(rows, histories, keys, pairs, review, name in ref["records"])
               for name, rows in methods.items()}
    return dict(dialog=DIALOG, reference=REFERENCE, keys=KEYS, review=REVIEW, fit=capture.FIT,
                methods=results, earlier=retention(dialog["runs"], groups),
                policies_ms=dialog["policies_ms"], sessions_ms=dialog["sessions_ms"],
                setup_ms=ref["setup_ns"]/1e6, gpu_peak_allocated=ref["gpu_peak_allocated"])


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
