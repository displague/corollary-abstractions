"""Grade sealed outputs. Separate arithmetic, complete plan and stored assignment."""
from collections import Counter, defaultdict
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import legal_score
import plan_capture as cap
import portion_score as g
import query_score
from plan_capture import chat, fit, HERE, pinned


KEYS = "4618de4c232b851a2b9cf75b6f0e4260e82caf9f7943684abe3561b7bafad731"
REVIEW = "a1ee8df395d5eb854179988d38072e12860b970454e6455a066954c239ad5820"
PINS = {
    "plan_dialog": "800f105caa4c87f88096e1b81d3d2eb18ceff469176195300fe9c8f992ba61c4",
    "plan_reference": "fdd5eacb4e12744d7e6919d79fea14a557591fa817162177e6d502280894420b"
}


def expected(key, text, conversation):
    op = "ratio" if conversation else key["kind"]
    i, j, d, target = (key[k] for k in ("i", "j", "d", "t"))
    plan = op, i, j, d, target
    if (not key["reason"].strip() or len(text.values) != 3
            or plan not in chat.model.plans(3) or op == "none"):
        raise ValueError("Unsupported key")
    if op == "missing":
        return plan, None
    x, y = text.values[i], text.values[j]
    if op == "ratio":
        problem = chat.Problem(text, ("new", i, j, d), target)
        if not conversation:
            return plan, problem.compute()[0]
        kind = key["kind"]
        whole = text.values[problem.source]
        if ((key["total"] != whole) != (kind == "edit")
                or key["user"]+key["assistant"] > whole):
            raise ValueError("Invalid assignment or edit")
        n = None if kind == "missing" else key["total"] if kind == "edit" else key[kind]
        return plan, None if n is None else problem.compute(n)[0]
    return plan, Fraction(x, y) if op == "div" else {"add": x+y, "mul": x*y, "sub": x-y}[op]


def labels(histories):
    keys = pinned(HERE/"plans_keys.json", KEYS)
    groups = [defaultdict(list), defaultdict(list)]
    for i, (lines, key) in enumerate(zip(histories, keys, strict=True)):
        text = chat.parse(lines[0])
        longer = i >= 48
        plan, value = expected(key, text, longer)
        if value != (None if key["answer"] is None else Fraction(key["answer"])):
            raise ValueError(f"Unverified answer at {i+1}")
        key.update(plan=plan, answer=value)
        groups[int(longer)][tuple(lines[:2]) if longer else text.values].append(i)
    single, conversations = (list(v.values()) for v in groups)
    if (len(single), len(conversations)) != (12, 4):
        raise ValueError("Unexpected families")
    for group in single:
        kinds = {keys[i]["kind"] for i in group}
        if (len(group) != 4 or not {"ratio", "missing"} <= kinds
                or not kinds.intersection(("mul", "div")) or not kinds.intersection(("add", "sub"))):
            raise ValueError("Incomplete numeral contrast")
    for group in conversations:
        if ({keys[i]["kind"] for i in group} != {"user", "assistant", "missing", "edit"}
                or len({tuple(keys[i][k] for k in ("plan", "user", "assistant")) for i in group}) != 1):
            raise ValueError("Incomplete allocation contrast")
    if Counter(k["d"] for k in keys[:48] if k["kind"] == "ratio") != {0: 4, 1: 4, 2: 4}:
        raise ValueError("Divisor imbalance")
    return keys, (single, conversations)


def sealed(directory):
    data = []
    for name, pin in PINS.items():
        obj = json.loads((directory/(name+".json")).read_bytes())
        if obj["inputs"] != cap.plan_reference.INPUT or fit.digest(g.stable(obj)) != pin:
            raise ValueError("Changed evidence requires new review")
        data.append(obj)
    dialog, llm = data
    if dialog["fit"] != cap.FIT or dialog["previous"] != cap.prior.FIT:
        raise ValueError("Different reader fit")
    system = llm["system"]
    if (system["mode"] != "greedy" or system["cap"] != g.qwen.CAP
            or system["revision"] != g.qwen.REV or system["dtype"] != "float16"
            or llm["files"]["model.safetensors"] != g.qwen.FILE
            or llm["instructions"] != cap.plan_reference.history.PROMPTS):
        raise ValueError("Different reference")
    return dialog, llm


def anonymous(methods):
    unique = {g.final(r) for rows in methods.values() for r in rows}
    return sorted(unique, key=lambda s: sha256(s.encode()).hexdigest())


def summarize(codes, keys, groups):
    def counts(indices):
        c = Counter(codes[i] for i in indices)
        return dict(right=c["+"], wrong=c["-"], unanswered=c["?"], extra=c["!"], quiet=c["."])
    rows = []
    for families in groups:
        indices = sorted(i for group in families for i in group)
        complete = ["".join(sorted(codes[i] for i in group)) for group in families]
        rows.append(dict(**counts(indices), three=complete.count("+++.")+complete.count("!+++"),
                         all_four=complete.count("+++."),
                         kinds={k: counts(i for i in indices if keys[i]["kind"] == k)
                                for k in sorted({keys[i]["kind"] for i in indices})}))
    return dict(codes=codes, single=rows[0], longer=rows[1],
                divisor=[counts(i for i, k in enumerate(keys[:48]) if k["d"] == d) for d in range(3)])


def provenance(rows, histories, keys, groups):
    result = Counter()
    exact = []
    for row, key in zip(rows[:48], keys[:48], strict=True):
        actual = tuple(row["turns"][0]["path"].get("plan", ()))
        result["attempted"] += bool(actual)
        result["operation"] += actual[:1] == key["plan"][:1]
        result["arguments"] += actual[:4] == key["plan"][:4]
        result["full"] += actual == key["plan"]
        exact.append(actual == key["plan"])
        if key["kind"] == "ratio":
            result["rate_full"] += actual == key["plan"]
    result["three_exact_plans"] = sum(
        all(exact[i] for i in group if keys[i]["kind"] != "missing") for group in groups[0])
    result["four_exact_plans"] = sum(all(exact[i] for i in group) for group in groups[0])
    for group in groups[1]:
        i = group[0]
        first, middle = rows[i]["turns"][:2]
        for j in group:
            if rows[j]["turns"][:2] != [first, middle]:
                raise ValueError("Changed opening or split at fixed prefix")
        key = keys[i]
        expected_shares = {k: asdict(v) for k, v in query_score.gold(histories[i], key).items()}
        opening = tuple(first["path"].get("plan", ())) == key["plan"]
        stored = middle["state"]["shares"] == expected_shares
        result["opening"] += opening
        result["stored"] += stored
        result["retained"] += (opening and stored and
                               middle["state"]["problem"] == first["state"]["problem"])
    return result


def prior_results(runs, schedules, names=("plain", "base", "previous", "ordered", "generated")):
    queries, _ = query_score.labels(schedules["query"])
    earlier = g.labels()
    legal = legal_score.labels([x[0] for x in schedules["legal"]])
    results = {}
    for name in names:
        data = {k: rows[name] for k, rows in runs.items() if k != "blind"}
        for k, rows in data.items():
            if [r["input"] for r in rows] != list(map(g.capture.digest, schedules[k])):
                raise ValueError("Changed retention schedule")
        past = "".join(g.result_for_row(r, y) for r, y in zip(data["previous"], earlier, strict=True))
        query = "".join(query_score.code(legal_score.number(g.public.extract(g.final(r))), y)
                        for r, y in zip(data["query"], queries, strict=True))
        rates = [legal_score.number(g.public.extract(g.final(r))) for r in data["legal"]]
        results[name] = dict(previous=past, query=query, legal=legal_score.summarize(rates, legal)["codes"],
                             opened=g.opened_scores(data))
    return results


def run(directory):
    dialog, llm = sealed(directory)
    schedules = cap.schedules()
    histories = schedules["blind"]
    keys, groups = labels(histories)
    methods = {**dialog["runs"]["blind"], **llm["records"]}
    labels_by_reply = {}
    for reply, (n, why) in zip(anonymous(methods), pinned(HERE/"plans_review.json", REVIEW), strict=True):
        if not why.strip() or n is not None and type(n) is not str:
            raise ValueError("Invalid annotation")
        labels_by_reply[reply] = None if n is None else Fraction(n)
    results = {}
    for name, rows in methods.items():
        ref = name in llm["records"]
        strict, reviewed, elapsed = [], [], []
        for row, lines, key in zip(rows, histories, keys, strict=True):
            if (row["input"] != g.capture.digest(lines) or min(row["turn_ns"]) <= 0
                    or len(row["replies" if ref else "turns"]) != len(lines)
                    or len(row["turn_ns"]) != len(lines) or sum(row["turn_ns"]) != row["ns"]):
                raise ValueError("Misaligned histories")
            reply = g.final(row)
            n = g.qwen.decode(reply) if ref else g.public.extract(reply)
            value = None if ref and row["cuts"][-1] else legal_score.number(n)
            strict.append(query_score.code(value, key))
            reviewed.append(query_score.code(labels_by_reply[reply], key))
            elapsed.append(row["ns"]/1e6)
        report = dict(strict=summarize("".join(strict), keys, groups),
                      reviewed=summarize("".join(reviewed), keys, groups),
                      median_ms=median(elapsed), p95_ms=sorted(elapsed)[60], total_ms=sum(elapsed))
        if ref:
            report.update(cuts=sum(sum(r["cuts"]) for r in rows),
                          last_cuts=sum(r["cuts"][-1] for r in rows))
        else:
            report.update(provenance=provenance(rows, histories, keys, groups))
        results[name] = report
    return dict(inputs=cap.plan_reference.INPUT, fit=cap.FIT, review=REVIEW, keys=KEYS, pins=PINS,
                methods=results, earlier=prior_results(dialog["runs"], schedules),
                policies_ms=dialog["policies_ms"], sessions_ms=dialog["sessions_ms"],
                setup_ms=llm["setup_ns"]/1e6, gpu_peak_allocated=llm["gpu_peak_allocated"])


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
