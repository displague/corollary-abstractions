"""Train-only attachment benchmark and independent conversation grading."""
from collections import defaultdict
from hashlib import sha256
import json
from math import isclose
from statistics import median

import mixed_checks as prior
import native_measurement

BINARY = prior.worker.BINARY
HERE = prior.HERE
digest = prior.digest
SOURCES = HERE/"lesson_use/attachment_sources.jsonl"
REPORT = HERE/"results/attachment_study.json"
FOLDS = HERE/"results/attachment_folds.json"
WEIGHTS = HERE/"attachment_weights.json"
TRAIN = ("immediate", "farthest", "longest", "majority", "shape", "lexical")
ARMS = ("immediate", "nearest", "lexical", "structural", "ranked")


def verify_archive():
    data = prior.roles.ewt.ARCHIVE/"en_ewt-ud-train.conllu"
    if sha256(data.read_bytes()).hexdigest() != prior.roles.ewt.PINS["train"]:
        raise ValueError("changed EWT training file")


def fit():
    """Run only for checkpoint reproduction. Live inference loads a frozen model."""
    verify_archive()
    raw, seconds, peak = native_measurement.execute(BINARY, b"", "fit-heads", cwd=HERE.parent)
    folds = list(map(json.loads, raw.splitlines()))
    weights = [{name: row.pop(name) for name in ("shape", "lexical")} for row in folds]
    cost = [row.pop("ns") for row in folds]
    return weights, dict(folds=folds, weights=digest(weights),
                         costs=dict(seconds=seconds, peak_bytes=peak, fold_ns=cost))


def cross_validate(folds):
    if [f["fold"] for f in folds] != list(range(5)):
        raise ValueError("fold roster")
    all_rows = []
    for fold in folds:
        rows = fold["rows"]
        test = fold["test"]
        if (sum(fold["docs"]) != 540 or test["all"]+fold["train"]["all"] != 592
                or len(rows) != test["eligible"] or test["nonadjacent"] != sum(r[1] > 1 for r in rows)
                or len(rows)+test["left"]+test["far"]+test["surface"] != test["all"]):
            raise ValueError("coverage")
        all_rows.extend(rows)
    if (sum(f["test"]["all"] for f in folds) != 592
            or len({r[0] for r in all_rows}) != len(all_rows)):
        raise ValueError("overlap")
    scores = {}
    for i, name in enumerate(TRAIN):
        def hits(rows, i=i):
            return sum(answer == picks[i] for _, answer, _, picks in rows)
        scores[name] = dict(correct=hits(all_rows), unscored=sum(r[3][i] == 0 for r in all_rows),
                            nonadjacent=hits([r for r in all_rows if r[1] > 1]),
                            novel=hits([r for r in all_rows if r[2]]),
                            wins_by_fold=[hits(f["rows"]) for f in folds])
    return dict(eligible=len(all_rows), total=592, arms=scores,
                novel=sum(r[2] for r in all_rows), nonadjacent=sum(r[1] > 1 for r in all_rows),
                gained=[line for line, gold, _, p in all_rows if p[3] != gold == p[5]],
                lost=[line for line, gold, _, p in all_rows if p[3] == gold != p[5]])


def heads(histories, frozen):
    wire = frozen+"\n"+"".join("\t".join(h[:-1])+"\n" for h in histories)
    raw, seconds, peak = native_measurement.execute(BINARY, wire.encode(), "heads", cwd=HERE.parent)
    records = list(map(json.loads, raw.splitlines()))
    if len(records) != len(histories):
        raise ValueError("lost attachment histories")
    times = [r.pop("ns") for r in records]
    return records, dict(seconds=seconds, peak_bytes=peak, median_ns=median(times), warm=times)


def sources():
    data = SOURCES.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != "446a50ed542ec0b93e333f16fede50ca80d07d3f99c67099b65737140fcf477a":
        raise ValueError("changed annotations")
    return list(map(json.loads, data.splitlines()))


def pick(record, arm):
    """Blind to reference addresses, query answers and dataset membership."""
    if record["incomplete"]:
        return {}, None
    pool = record["heads"]
    joins = record["joins"]

    def members(j):
        return (j["rate"], j["source"], j["direct"])

    groups = defaultdict(list)
    for i, h in enumerate(pool):
        groups[tuple(h["number"])].append(i)
    if arm in ("ranked", "structural"):
        if joins and arm == "ranked":
            def score(join):
                return sum(pool[i]["score"] for i in members(join))
            highest = max(map(score, joins))
            joins = [j for j in joins if isclose(score(j), highest, abs_tol=1e-7, rel_tol=0)]
        # Preserve all tied occurrences. Do not turn an absent head into a choice.
        edges = {}
        for number, options in groups.items():
            proposals = {i for j in joins for i in members(j) if i in options}
            if len(proposals) == 1 and all(proposals.intersection(members(j)) for j in joins):
                edges[number] = next(iter(proposals))
    else:
        edges = {}
        for number, options in groups.items():
            first = min(options, key=lambda i: pool[i]["offset"])
            if arm == "lexical":
                first = max(options, key=lambda i: pool[i]["score"])
            if arm != "immediate" or pool[first]["offset"] == 1:
                edges[number] = first
        joins = [j for j in joins if set(members(j)).issubset(edges.values())]
    return ({k: pool[i]["word"] for k, i in edges.items()},
            joins[0] if len(joins) == 1 else None)


def validate_candidates(h, record):
    pool = record["heads"]
    for p in pool:
        if (not prior.text(h, p["number"]).isdigit() or not prior.text(h, p["word"]).isalpha()
                or p["number"][0] != p["word"][0] or p["number"][2] >= p["word"][1]
                or not 1 <= p["offset"] <= 4
                or not isclose(sum(cost for key, cost in p["features"]), p["score"], abs_tol=1e-7)):
            raise ValueError("invalid head evidence")
    for link in record["joins"]:
        a, b, c = (pool[link[k]] for k in ("rate", "source", "direct"))
        requested = prior.text(h, link["requested"]).lower()
        base = prior.text(h, link["base"]).lower()
        if (len({x["number"][0] for x in (a, b, c)}) != 3
                or link["requested"][0] != len(h)-2 or link["base"][0] != a["number"][0]
                or not all(prior.text(h, x["word"]).lower() == requested for x in (a, c))
                or (base != prior.text(h, b["word"]).lower() and not link["witnesses"])):
            raise ValueError("invalid unit join")


def grade(histories, records, refs):
    per_row = []
    for h, rec, ref in zip(histories, records, refs, strict=True):
        validate_candidates(h, rec)
        row = {}
        for arm in ARMS:
            edges, join = pick(rec, arm)
            outcomes = []
            for number, noun in ref["numbers"]:
                if not prior.text(h, number).isdigit() or not prior.text(h, noun).isalpha():
                    raise ValueError("invalid target annotation")
                actual = edges.get(tuple(number))
                outcomes.append("u" if not actual else "c" if actual == noun else "w")
            chain = "u" if not join else ("c" if join["base"] == ref["base"]
                                          and join["requested"] == ref["unit"]
                                          and set(outcomes) == {"c"} else "w")
            row[arm] = ["".join(outcomes), chain]
        per_row.append(row)
    return {arm: dict(heads="".join(r[arm][0] for r in per_row),
                      rates="".join(r[arm][1] for r in per_row)) for arm in ARMS}


MODEL_PIN = "81a3732f172e3137ffe2c8e1cb5d87836e14187d079f130e1e3014f52b3ea4b3"
FOLD_PIN = "93e2d75e587f71e0ad285b13eb0b48949ac8a573821a6c7caf82028fc227250d"


def frozen():
    weights = json.loads(WEIGHTS.read_bytes())
    runs = json.loads(FOLDS.read_bytes())
    if (digest(weights) != MODEL_PIN or runs["weights"] != MODEL_PIN
            or digest(runs["folds"]) != FOLD_PIN):
        raise ValueError("changed model or cross-validation data")
    return weights[0]["lexical"], runs["folds"]


def collect():
    verify_archive()
    weights, folds = frozen()
    histories = prior.inputs("open")+prior.inputs("independent")
    records, forward = heads(histories, weights)
    reverse, backward = heads(histories[::-1], weights)
    if records != reverse[::-1]:
        raise ValueError("changed order")
    corpus = prior.roles.ewt.ARCHIVE/"en_ewt-ud-train.conllu"
    check_witnesses(histories, records, corpus.read_text(encoding="utf8"))
    data = summarize(histories, records, folds)
    return dict(evidence=data, semantic_sha256=digest(data),
                costs=dict(forward=forward, reverse=backward, binary_sha256=sha256(BINARY.read_bytes()).hexdigest()))


def summarize(histories, records, folds):
    refs = sources()
    return dict(weights=MODEL_PIN, inputs=digest(histories), proposals=records,
                training=cross_validate(folds), layout=grade(histories[:12], records[:12], refs[:12]),
                mixed=grade(histories[12:], records[12:], refs[12:]))


RESULT = "dfc3c2e957c863ff9afe802de5a498b139bd00c9a516df2ff1c00b315570a52b"


def validate(report):
    data = report["evidence"]
    if report["semantic_sha256"] != RESULT or digest(data) != RESULT:
        raise ValueError("changed unit attachment report")
    _, folds = frozen()
    if summarize(prior.inputs("open")+prior.inputs("independent"), data["proposals"], folds) != data:
        raise ValueError("changed attachment grading")
    return report


def saved():
    return validate(json.loads(REPORT.read_bytes()))


def measure():
    return validate(collect())


def display(report):
    data = report["evidence"]
    training = data["training"]
    print("\nQuantity attachment, conditional on supplied counts. No ownership score.")
    print("EWT train-only document folds,", training["arms"]["lexical"]["correct"],
          "correct of", training["eligible"], "eligible,", training["total"], "total.")
    for arm, row in data["mixed"].items():
        print(f"{arm:14} {row['heads'].count('c'):2}/72 noun links, {row['rates'].count('c'):2}/24 rate links on opened cases.")


def transformation(lemma, plural):
    pos = 0
    for a, b in zip(lemma, plural):
        if a != b:
            break
        pos += 1
    return (lemma[pos:], plural[pos:]) if pos >= 2 and lemma != plural else None


def check_witnesses(histories, records, corpus):
    """Re-read external numbered rows independently of the Rust lexicon."""
    tokens = {}
    doc = None
    for i, line in enumerate(corpus.splitlines(), 1):
        if line.startswith("# newdoc id = "):
            doc = line
        f = line.split("\t")
        if (doc and len(f) == 10 and f[0].isdigit() and f[3] == "NOUN"
                and "Number=Plur" in f[5].split("|") and f[1].isalpha() and f[2].isalpha()):
            tokens[i] = (doc, f[2].lower(), f[1].lower())
    for h, record in zip(histories, records, strict=True):
        for p in record["morphology"]:
            plural = prior.text(h, record["heads"][p["source"]]["word"]).lower()
            lemma = prior.text(h, p["base"]).lower()
            exact, related, forms = set(), set(), set()
            for line in p["exact"]:
                document, base, word = tokens[line]
                if (base, word) != (lemma, plural) or document in exact:
                    raise ValueError("incorrect exact noun witness")
                exact.add(document)
            change = transformation(lemma, plural)
            for line in p["related"]:
                document, base, word = tokens[line]
                if (document in related or base in forms or base == lemma or change is None
                        or change != transformation(base, word)):
                    raise ValueError("incorrect rule witness")
                related.add(document)
                forms.add(base)
            for line in p["conflicts"]:
                document, base, word = tokens[line]
                if (base == lemma) == (word == plural):
                    raise ValueError("incorrect competing inflection")
            if p["selected"] and len(exact) < 2 and len(related) < 4:
                raise ValueError("insufficient morphology evidence")
        for link in record["joins"]:
            base = prior.text(h, link["base"]).lower()
            if base == prior.text(h, record["heads"][link["source"]]["word"]).lower():
                if link["witnesses"]:
                    raise ValueError("unexpected evidence for repeated word")
                continue
            if not any(p["selected"] and p["source"] == link["source"] and p["base"] == link["base"]
                       and p["exact"]+p["related"] == link["witnesses"] for p in record["morphology"]):
                raise ValueError("missing morphological support")
