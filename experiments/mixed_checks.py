"""Independently check offsets, arithmetic, ownership and intervention effects."""
from collections import Counter
import json

import mixed_measurements as worker
import role_suggestions as roles

digest = roles.digest
HERE = worker.HERE
REPORT = HERE/"results/mixed_measurements.json"
PARTS = {
    "inputs": "4d6789a4e7e130d8d06f2d8bac00e16d0b851d2207d287f5a7fb5b6997bb1f6c",
    "key": "14d9e3bc09df50a1cc03a4c4985a74d453d06adf55756feb4eb08dca02b4c5b0",
    "second": "a60602b2ed7c0eefc63d986eb01a41c8bdeb4967e0915e5fddb51e6311afe449",
}
CAPTURES = {"open": "1eea9f710eda234e5b525b9d031c1bafa49be6812ba662dd7a5b0f6afd7b6902",
            "independent": "977f6e5a7c3552797d486f0ffed8bc16fad5df2d8c125fc70696b66c959da22d"}
# Third reading of previously published inputs, blind to predictions and keys.
SOURCES = [(1, 2), (2, 1), (1, 2), (2, 1), (1, 2), (None, None), (2, 1),
           (None, None), (1, 2), (2, 1), (1, 2), (2, 1)]


def part(name):
    path = HERE/"lesson_use"/("mixed_"+name+".jsonl")
    values = list(map(json.loads, path.read_bytes().splitlines()))
    if len(values) != 24 or digest(values) != PARTS[name]:
        raise ValueError("changed split measurement data")
    return values


def references(study):
    if study == "open":
        return [dict(k, target_source=a, other_source=b, rate_source=0)
                for k, (a, b) in zip(roles.check_layout(), SOURCES, strict=True)]
    keys = part("key")
    for k, other in zip(keys, part("second"), strict=True):
        for field in ("target", "other", "unit", "answer", "other_answer",
                      "target_source", "other_source", "rate_source"):
            if other[field] != k[field]:
                raise ValueError("unresolved independent reading")
    return keys


def inputs(study):
    return roles.layout("inputs") if study == "open" else part("inputs")


def text(history, span):
    turn, start, end = span
    if not (0 <= turn < len(history)-1 and 0 <= start < end <= len(history[turn])):
        raise ValueError("source outside visible history")
    return history[turn][start:end]


def values(history, row, pair):
    source = row["sources"]
    tokens = [text(history, s) for s in source]
    labels = {}
    if row["who"] not in (0, 1) or tokens[10+row["who"]] != tokens[0]:
        raise ValueError("queried owner")
    if tokens[5].casefold() != tokens[1].casefold() or source[4][0] != source[2][0]:
        raise ValueError("rate binding")
    if [c[0] for c in pair] != source[10:12] or sorted(c[1] for c in pair) != [source[6], source[8]]:
        raise ValueError("incomplete assignment")
    for name, amount, result, via in pair:
        owner = text(history, name)
        n = int(text(history, amount))
        unit = tokens[7 if amount == source[6] else 9]
        rate = int(tokens[4]) if via else 1
        if via == (unit.casefold() == tokens[1].casefold()):
            raise ValueError("changed conversion direction")
        if min(n, result, rate) <= 0 or divmod(result, rate) != (n, 0):
            raise ValueError("noninvertible conversion")
        if owner in labels:
            raise ValueError("repeated owner")
        labels[owner] = (amount[0], result)
    return labels


def audit(history, row):
    if "answers" not in row:
        if not row["gap"]["ask"]:
            raise ValueError("unexplained abstention")
        return
    order, zero, review, direct = row["answers"]
    if zero is not None or review != direct:
        raise ValueError("changed control comparison")
    for pair in row["answers"]:
        if pair:
            values(history, row, pair)
    if bool(review) != bool(row["spoken"]) or bool(review) == bool(row["gap"]):
        raise ValueError("invalid rendering")
    first, trace = row["traces"]
    if not trace:
        if review or first:
            raise ValueError("decision without trace")
        return
    n = len(row["links"])
    if n not in (1, 2) or first["checks"] != 2**n or first["requests"] or first["stop"] != "Budget":
        raise ValueError("incomplete proposal pool")
    if not review:
        return
    if (trace["stop"] != "Equivalent" or trace["failed"] or trace["pending"]
            or [i for i, b in trace["revised"]] != list(range(n))
            or trace["checks"] != 2**(n+1)-1 or len(trace["live"]) != 1
            or trace["requests"] != n):
        raise ValueError("unsupported acceptance")
    live = trace["live"][0]
    if sorted([live]+[x[0] for x in trace["removed"]]) != list(range(2**n)):
        raise ValueError("lost alternative")
    if live != sum(b << i for i, b in trace["revised"]):
        raise ValueError("unjustified branch")

    # Independently follow both chains of references, even when totals match.
    names = row["sources"][10:]
    for i, link in reversed(list(enumerate(row["links"]))):
        if [text(history, x).casefold() for x in names] != [text(history, x).casefold() for x in link[:2]]:
            raise ValueError("broken reference")
        names = link[2:]
        if i == 1:
            if not all([a, b] in row["shared"] for a, b in zip(row["links"][0][:2], names, strict=True)):
                raise ValueError("uncited alias")
    if [text(history, x).casefold() for x in names] != [text(history, x).casefold() for x in row["marks"]]:
        raise ValueError("broken mark")
    for i, claim in enumerate(review):
        pos = i
        for link in reversed(row["links"]):
            ordered = sorted(range(4), key=link.__getitem__)
            if any(ordered[j]//2 == ordered[j+1]//2 for j in range(3)):
                raise ValueError("no local pair")
            pos = ordered[ordered.index(pos)^1]-2
        if claim[1][0] != row["marks"][pos][0]:
            raise ValueError("swapped amount provenance")
    request = text(history, row["sources"][0])
    unit = text(history, row["sources"][1])
    number = review[row["who"]][2]
    if request not in row["spoken"][0] or f"{number} {unit}." not in row["spoken"][0]:
        raise ValueError("spoken result changed")


def reading(record, name):
    row = record["tie"] if name == "tie" and record["tie"] else record["original"]
    position = 2 if name == "tie" else worker.ARMS.index(name)
    return row, row["answers"][position] if "answers" in row else None


def score(histories, keys, records, name):
    outcomes = []
    strict = []
    gaps = Counter()
    for i, (h, k, record) in enumerate(zip(histories, keys, records, strict=True)):
        row, pair = reading(record, name)
        if pair is None:
            gaps[(row["gap"] or {}).get("missing", "dispute")] += 1
            outcomes.append("u" if k["answer"] is not None else "a")
            continue
        claims = values(h, row, pair)
        if k["answer"] is None:
            outcomes.append("x")
            continue
        hit = pair[row["who"]][2] == k["answer"]
        outcomes.append("c" if hit else "w")
        if (hit and text(h, row["sources"][0]) == k["target"]
                and text(h, row["sources"][1]) == k["unit"]
                and row["sources"][4][0] == k["rate_source"]
                and claims == {k["target"]: (k["target_source"], k["answer"]),
                               k["other"]: (k["other_source"], k["other_answer"])}):
            strict.append(i)
    pairs = [i//2 for i in range(0, len(keys), 2)
             if all(k["answer"] is not None and k["other_answer"] is not None for k in keys[i:i+2])]
    return dict(outcomes="".join(outcomes), correct=outcomes.count("c"), wrong=outcomes.count("w"),
                unscored=outcomes.count("u"), extra=outcomes.count("x"), withheld=outcomes.count("a"),
                both_sources=strict, eligible_pairs=pairs, gaps=dict(gaps),
                complete=[p for p in pairs if 2*p in strict and 2*p+1 in strict])


def mutations(histories, records):
    """Compare the same typed claims after editing one supplied number or no number."""
    for i, (h, r) in enumerate(zip(histories, records, strict=True)):
        row, pair = reading(r, "review")
        if not pair:
            continue
        rate = int(text(h, row["sources"][4]))
        for delta in (4, 6, 8, None):
            changed = list(h)
            at = row["sources"][delta] if delta else None
            if at:
                t, a, b = at
                changed[t] = h[t][:a]+str(int(h[t][a:b])+1)+h[t][b:]
            else:
                changed[0] += " "
            expected = values(h, row, pair)
            for owner, amount, result, via in pair:
                if via and delta == 4:
                    result += int(text(h, amount))
                if amount == at:
                    result += rate if via else 1
                expected[text(h, owner)] = amount[0], result
            yield i, delta, changed, expected


def wire(histories):
    return ["\t"+"\t".join(h[:-1]) for h in histories]


def intervention(histories, records, observed):
    checks = []
    for (i, changed, h, expected), rec in zip(mutations(histories, records), observed, strict=True):
        row, pair = reading(rec, "review")
        audit(h, row)
        if not pair or values(h, row, pair) != expected:
            raise ValueError("edit did not reach the right dependent")
        checks.append([i, changed, digest(h), digest(rec)])
    return checks


def grade(study, captured, edited):
    histories = inputs(study)
    if digest(captured) != CAPTURES[study] or digest(histories) != captured["inputs"]:
        raise ValueError("changed pre-key decisions")
    records = captured["records"]
    for history, rec in zip(histories, records, strict=True):
        audit(history, rec["original"])
        if rec["tie"]:
            audit(history, rec["tie"])
    keys = references(study)
    arms = {arm: score(histories, keys, records, arm) for arm in worker.ARMS}
    return dict(arms=arms, checks=intervention(histories, records, edited),
                capture=captured, edits=edited, references=digest(keys))


def contrast():
    rows = roles.layout("inputs")
    sample = list(rows[0])
    sample[3] = "Eli handed birch to June in exchange for flax."
    return [rows[0], sample]


def collect():
    # Freeze both outputs before opening either answer file.
    captured = {study: worker.capture(inputs(study)) for study in CAPTURES}
    evidence, costs = {}, {}
    for study, report in captured.items():
        current = report["evidence"]
        altered = [h for _, _, h, _ in mutations(inputs(study), current["records"])]
        edits, clock = worker.read(wire(altered)) if altered else ([], None)
        evidence[study] = grade(study, current, edits)
        costs[study] = dict(report["costs"], intervention=clock)
    challenge, costs["contrast"] = worker.read(wire(contrast()))
    evidence["contrast"] = dict(inputs=contrast(), records=challenge)
    return dict(evidence=evidence, semantic_sha256=digest(evidence), costs=costs)


RESULT = "895cad3890b3c8cf19425ba5357270b9498ca3191d3fac7d7ced80401a390560"
LOGITS = "aed4618d39886908f1a3c99ffe251063f44d1329c3ef3be338ac481913066f3d"


def replay_scores(study, captured):
    path, pin = ((roles.SCORES, roles.SCORE_PIN) if study == "open"
                 else (HERE/"lesson_use/mixed_logits.jsonl", LOGITS))
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if roles.sha256(data).hexdigest() != pin:
        raise ValueError("mixed score file changed")
    by_key = {row["source_id"]: row for row in map(json.loads, data.splitlines())}
    rows, lines = [], []
    for h in inputs(study):
        spans = []
        for turn, message in enumerate(h[:-1]):
            scores = by_key[digest(message)]
            if [s["weights_sha256"] for s in scores["seeds"]] != captured["proposals"]["seeds"]:
                raise ValueError("reader weights changed")
            spans.extend((turn, a, b, bits) for a, b, bits in roles.ownership(scores))
        rows.append(spans)
        header = ";".join(",".join(map(str, item)) for item in spans)
        lines.append("\t".join([header, *h[:-1]]))
    if digest(rows) != captured["proposals"]["addresses"] or digest(lines) != captured["wire"]:
        raise ValueError("reader proposals changed")


def validate(report):
    evidence = report["evidence"]
    if digest(evidence) != RESULT or report["semantic_sha256"] != RESULT:
        raise ValueError("changed split measurement decisions")
    for study in CAPTURES:
        data = evidence[study]
        replay_scores(study, data["capture"])
        if grade(study, data["capture"], data["edits"]) != data:
            raise ValueError("changed split measurement score")
    if contrast() != evidence["contrast"]["inputs"]:
        raise ValueError("changed exchange contrast")
    return report


def saved():
    return validate(json.loads(REPORT.read_bytes()))


def measure():
    return validate(collect())


def display(report):
    print("\nSeparate split-quantity diagnostic, Rust review, experimental only")
    for study in CAPTURES:
        arm = report["evidence"][study]["arms"]["review"]
        print(f"{study:14} {arm['correct']} correct, {arm['wrong']} wrong, "
              f"{arm['unscored']} unscored, {arm['extra']} extra, "
              f"{len(arm['both_sources'])} with both source links")
