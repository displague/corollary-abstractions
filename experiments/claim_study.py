"""Recheck list evidence, choices and both owners in the common runner."""
from collections import Counter
import json

import claim_checks
import claim_measurement as reader
import expression_study as prior
from route_checks import require

digest = reader.digest
DATA = prior.DATA
REPORT = reader.expression.HERE / "results/claim_study.json"
FRESH = "claims"
STUDIES = (*prior.STUDIES, FRESH)
PINS = dict(inputs="2d7f006f7206b970d260917d65cbfa5acc19165339d3c7dbedbec049784368a5",
            key="990192cb3176793bac84b02d4e0a6410a0734c0a70a72370a71e96710e2aa057",
            second="c0b6129a3d4e2645bf44d3e42123697fa0134e49b819d11d0adcb5f84cd3f3a9")
SEALED = "13146bd075aa427336d63d738e78faff5e202ed4d32a1e29366f6982ca7539d0"
RAW = "7218565ebe75c00ce20c50ea424cdaf6a852b493b1e78ebc2454224416e3204b"
EVENTS = "d4975567f9b7192ffd4e71b9bd1a1fb90c4d5dee0800d50d808f0c9a6a94f68d"
RESULT = "0718e78dc7b6c162dda326bad635e0f28ede66b53165f85835e0ec6ad8869e5f"


def lines(name):
    return list(map(json.loads, (DATA/f"claims_{name}.jsonl").read_bytes().splitlines()))


def part(name):
    items = lines(name)
    require(len(items) == 40 and digest(items) == PINS[name], "changed claims sample")
    return items


def receipts():
    raw = json.loads((DATA / "claims_inquiry.json").read_bytes())
    rows = lines("events")
    tags = {row["source_id"]: row for row in rows}
    require(len(tags) == len(rows) and digest(tags) == EVENTS and digest(raw) == RAW,
            "changed neural sources")
    return raw, tags


def select(row, decision, policy):
    if policy in ("review", "filtered", "order", "event"):
        return row, policy
    if policy in ("on", "off"):
        index = (decision[policy] or {}).get("id")
    else:
        index = decision[policy]
    return {**row, "selected": {"review": index}}, "review"


def describe(grades, eligible, previous):
    total = Counter(grades)
    hits = {i for i, c in enumerate(grades) if c == "c"}
    old = {i for i, c in enumerate(previous) if c == "c"}
    return dict(outcomes=grades, counts=dict(total), strict=len(hits),
                pairs=[p for p in eligible if grades[2*p:2*p+2] == "cc"],
                gains=sorted(hits-old), losses=sorted(old-hits),
                questions=total["u"]+total["a"],
                transitions=dict(Counter(a+b for a, b in zip(previous, grades, strict=True))))


def grade(study, histories, rows, variants, decisions):
    if study == "contrast":
        return dict(replies=[bool(d["spoken"]) for d in decisions])
    fresh = study == FRESH
    keys = prior.grader.read_verified(part("key"), part("second")) if fresh else prior.references(study)
    usable = [k["answer"] is not None and k["other_answer"] is not None for k in keys]
    eligible = [i//2 for i in range(0, len(keys), 2) if all(usable[i:i+2])]
    if fresh:
        require(usable == [True, True, False, False]*10, "group mismatch")
    arms = {}
    for unit in ("text", "guarded"):
        result = {}
        for policy in ("review", "order", "event", "filtered", "sole", "off", "direct", "bare", "on"):
            codes = []
            for h, k, r, v, d in zip(histories, keys, rows, variants, decisions, strict=True):
                projected, name = select(r, d, policy)
                codes.append(prior.grader.outcome(h, k, projected, v, name, unit))
            grades = "".join(codes)
            previous = result["review"]["outcomes"] if result else grades
            result[policy] = describe(grades, eligible, previous)
        arms[unit] = result
    return dict(references=digest(keys), eligible=eligible, policies=arms,
                gaps=dict(Counter(r["gap"] for r in rows if r["gap"])),
                stops={name: dict(Counter((d[name] or {}).get("stop", "empty")
                                          for d in decisions)) for name in ("off", "on")},
                partial=[i for i, r in enumerate(rows) if r["gap"] == "limit"])


def fresh_capture(h, raw, tags, saved, sealed):
    if saved is None:
        sample = reader.capture(h) if sealed is None else sealed
        require(prior.owner.raw_receipt(sample) == raw, "changed permission scores")
        data = sample["evidence"]
        costs = sample["costs"]
    else:
        data = dict(weights=reader.expression.PIN, base=prior.previous.expand(saved["baseline"], None),
                    expressions=saved["expressions"], claims=saved["claims"])
        costs = None
    require(digest(data) == SEALED, "changed frozen decisions")
    base = data["base"]
    prior.verify_base(h, base, raw, tags, saved is None)
    for t, r, variant in zip(h, base["records"]["request"], data["expressions"], strict=True):
        prior.checks.audit(t, r, variant, external=saved is None)
    compact = prior.previous.compact(base, True)
    require(prior.previous.expand(compact, None) == base, "lossy capture")
    return base, data["expressions"], data["claims"], compact, costs


def assemble(actions, routes, expressions, *, archived=None, sealed=None):
    require(expressions["semantic_sha256"] == digest(expressions["evidence"]) == prior.RESULT,
            "expression precedent drift")
    raw, tags = prior.streams()
    raw[FRESH], tags[FRESH] = receipts()
    evidence, costs = {}, {}
    for study in STUDIES:
        saved = archived["evidence"][study] if archived is not None else None
        item = {}
        if study == FRESH:
            h = part("inputs")
            base, variants, decisions, compact, costs[study] = fresh_capture(
                h, raw[study], tags[study], saved, sealed)
            item.update(baseline=compact, expressions=variants)
        else:
            h = prior.inputs(study)
            old = expressions["evidence"][study]
            base = prior.unpack(study, old, actions, routes)
            require(digest(base) == old["source"], "changed owner hypotheses")
            variants = old["expressions"]
            if saved is None:
                rows = base["records"]["request"]
                wire = prior.owner.wire(h, {**base, "records": rows}, raw[study], tags[study])
                decisions, costs[study] = reader.compare(wire, rows, variants)
            else:
                decisions = saved["claims"]
        rows = base["records"]["request"]
        for t, r, v, d in zip(h, rows, variants, decisions, strict=True):
            claim_checks.audit(t, r, v, d, external=saved is None)
        item.update(source=digest(base), claims=decisions, scores=grade(study, h, rows, variants, decisions))
        evidence[study] = item
    if archived is not None:
        require(archived["evidence"] == evidence, "changed claim audit")
        costs = archived["costs"]
    return dict(evidence=evidence, semantic_sha256=digest(evidence), costs=costs)


def run(actions, routes, expressions, *, saved):
    archive = json.loads(REPORT.read_bytes()) if saved else None
    if saved:
        require(archive["semantic_sha256"] == RESULT, "changed saved claim report")
    report = assemble(actions, routes, expressions, archived=archive)
    require(report["semantic_sha256"] == RESULT, "changed claim conclusions")
    return report


def display(report):
    print("\nConditional assignments with shared unit text. One request vs identical proposals.")
    print("study          prior   filtered   off   on   direct   bare   pairs   wrong*   questions   limits")
    for name, item in report["evidence"].items():
        if name == "contrast":
            continue
        score = item["scores"]
        p = score["policies"]["text"]
        on = p["on"]
        errors = sum(on["counts"].get(k, 0) for k in "wxfb")
        print(f"{name:14} {p['review']['strict']:5} {p['filtered']['strict']:10} {p['off']['strict']:5}"
              f" {on['strict']:4} {p['direct']['strict']:8} {p['bare']['strict']:6}"
              f" {len(on['pairs']):7} {errors:8} {on['questions']:11} {len(score['partial']):8}")
    print("* Includes incomplete units, incorrect sources and unsupported answers. Limits are abstentions.")
