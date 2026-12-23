"""Compare two conditional assignments separately from current authority."""
from collections import Counter
import json

import claim_study as prior
import report_pair_checks
import report_pair_measurement as reader
from route_checks import require

expression = prior.prior
owner = expression.owner
digest = reader.digest
DATA = prior.DATA
REPORT = reader.prior.expression.HERE / "results/report_pair_study.json"
FRESH = "reports"
STUDIES = (*prior.STUDIES, FRESH)
PINS = dict(inputs="905b4ba47319af266db2e46eafc8ab2b9b3ffc48cfc3c83afba4c1d37183672f",
            key="824410ebf75c421ff939ac626d600e1584552b9657631a3f1cefe140fe3f93fd",
            second="f9ed326ddbb26dd6babb65659251694230c0d49ab3e5f6b2a81278006c22f2c2")
SEALED = "625c5e78a4a31053d04d98eced30e584926e228b99b36a7bba191fe5db170c0c"
RAW = "236321da8ba0aee954109fd0b38b5f008cb16f57ed7cf2ea4f8d1c50d1af8135"
EVENTS = "295ce94be172470e0314e4964fc335e7c6b3fc51a36a0eca8765dfc604529998"
RESULT = "ebaee1fad0c566d31b133db9f6514d764d4c69be2686d196db102171240684d7"


def lines(name):
    return list(map(json.loads, (DATA/f"reports_{name}.jsonl").read_bytes().splitlines()))


def part(name):
    items = lines(name)
    require(len(items) == 32 and digest(items) == PINS[name], "changed source-pair data")
    return items


def references(histories):
    keys = part("key")
    for a, b in zip(keys, part("second"), strict=True):
        fields = ("target", "other", "marks", "first", "second", "current", "amount", "unit")
        require(all(a[k] == b[k] for k in fields), "source readers disagree")
    # The two equally scoped controls name opposite allocations of the
    # same lots. They independently label the final quantity of each lot.
    result = []
    for i in range(0, len(keys), 4):
        group = keys[i:i+4]
        a, _, b, _ = group
        require({a["current"], b["current"]} == {0, 1}, "missing reversal")
        actual = {r["current"]: r["amount"] for r in (a, b)}
        for k, h in zip(group, histories[i:i+4], strict=True):
            require(all(a[s] == k[s] for s in ("target", "other", "marks", "unit"))
                    and histories[i][:3] == h[:3] and actual.get(k["current"]) == k["amount"],
                    "changed source allocation")
            require(all(h[n].split()[0] == m for n, m in enumerate(k["marks"])), "lot order")
            result.append(dict(k, values=[actual[0], actual[1]]))
    return result


def readings(d, arm):
    if d[arm] is None:
        return []
    return [d["readings"][n] for n in d["pairs"][d[arm]]]


def strict(h, r, v, pair, key):
    text = lambda a: owner.checks.text(h, a)
    term = expression.checks.term(r, v, "text")
    if term is None or text(term) != key["unit"]:
        return False
    for clause, side in zip(pair, [key["first"], key["second"]], strict=True):
        names = [key["target"], key["other"], *key["marks"]]
        if (text(clause["target"]) != key["target"] or clause["side"] != side or
                list(map(text, clause["links"])) != names or
                list(map(text, clause["marks"])) != key["marks"] or not clause["answers"]):
            return False
        for j, (person, source, amount, _) in enumerate(clause["answers"]):
            pos = side ^ j
            if text(person) != names[j] or source[0] != pos or amount != key["values"][pos]:
                return False
    path = r["routes"]["paths"][r["routes"]["selected"]]
    return (path["rate"] is not None and
            r["pool"]["heads"][path["rate"]]["number"][0] == 2)


def summary(histories, rows, variants, pairs):
    keys = references(histories)
    changed = [k["first"] != k["second"] for k in keys]
    data = {"references": digest(keys), "always_same": changed.count(False),
            "always_different": changed.count(True), "policies": {}}
    for arm in ("structure", "grammar"):
        hit, wrong, refused, alerts, misclassified, missing, equal = [], [], [], [], [], [], []
        for i, (h, row, v, d, k) in enumerate(zip(histories, rows, variants, pairs, keys, strict=True)):
            if k["values"][0] == k["values"][1]:
                equal.append(i)
            pair = readings(d, arm)
            if not pair:
                refused.append(i)
            else:
                (hit if strict(h, row, v, pair, k) else wrong).append(i)
                diff = pair[0]["side"] != pair[1]["side"]
                if diff != changed[i]:
                    misclassified.append(i)
                if diff:
                    alerts.append(i)
            if k["current"] is None and i not in alerts:
                missing.append(i)
        data["policies"][arm] = dict(strict=hit, wrong=wrong, unscored=refused, different=alerts,
             wrong_relation=misclassified, missed_unresolved=missing,
             false_alarm=[i for i in alerts if keys[i]["current"] is not None],
             equal_total=equal, equal_strict=sorted(set(equal) & set(hit)))
    return data


def opened_claims(histories, pairs):
    # Post-hoc conflict probe. Each older report describes the same two
    # assignments as the group's two labelled examples. Check the unordered
    # set of owner/source/value triples. No current-authority grade.
    keys = prior.part("key")
    results = {}
    for arm in ("structure", "grammar"):
        hit, wrong, missing = [], [], []
        for i in range(3, len(keys), 4):
            pair = readings(pairs[i], arm)
            if not pair:
                missing.append(i)
                continue
            expected, observed = set(), set()
            for k in keys[i-3:i-1]:
                expected.add(((k["target"], k["target_source"], k["answer"]),
                              (k["other"], k["other_source"], k["other_answer"])))
            for clause in pair:
                observed.add(tuple((owner.checks.text(histories[i], p), s[0], amount)
                                   for p, s, amount, _ in clause["answers"] or ()))
            (hit if len(expected) == 2 and expected == observed else wrong).append(i)
        results[arm] = dict(hits=hit, wrong=wrong, missing=missing)
    return results


def historical(study, item, actions, routes, expressions):
    if study == prior.FRESH:
        return prior.part("inputs"), expression.previous.expand(item["baseline"], None), item["expressions"]
    old = expressions["evidence"][study]
    return expression.inputs(study), expression.unpack(study, old, actions, routes), old["expressions"]


def fresh(h, saved, sealed):
    raw = json.loads((DATA/"reports_inquiry.json").read_bytes())
    rows = lines("events")
    tags = {r["source_id"]: r for r in rows}
    require(digest(raw) == RAW and len(tags) == len(rows) and digest(tags) == EVENTS, "score drift")
    if saved is None:
        sample = reader.capture(h) if sealed is None else sealed
        require(owner.raw_receipt(sample) == raw, "inquiry drift")
        evidence, costs = sample["evidence"], sample["costs"]
    else:
        evidence = dict(weights=reader.prior.expression.PIN,
                        base=expression.previous.expand(saved["baseline"], None),
                        expressions=saved["expressions"], claims=saved["claims"], reports=saved["reports"])
        costs = None
    require(digest(evidence) == SEALED, "changed sealed report stream")
    base = evidence["base"]
    expression.verify_base(h, base, raw, tags, saved is None)
    for t, r, v, d in zip(h, base["records"]["request"], evidence["expressions"],
                           evidence["claims"], strict=True):
        expression.checks.audit(t, r, v, external=saved is None)
        prior.claim_checks.audit(t, r, v, d, external=saved is None)
    compact = expression.previous.compact(base, True)
    require(expression.previous.expand(compact, None) == base, "lossy report capture")
    return base, dict(baseline=compact, expressions=evidence["expressions"],
                      claims=evidence["claims"], reports=evidence["reports"]), costs


def assemble(actions, routes, expressions, claims, *, archived=None, sealed=None):
    require(claims["semantic_sha256"] == digest(claims["evidence"]) == prior.RESULT,
            "changed claims precedent")
    raw, tags = expression.streams()
    raw[prior.FRESH], tags[prior.FRESH] = prior.receipts()
    evidence, costs = {}, {}
    for study in STUDIES:
        saved = archived["evidence"][study] if archived is not None else None
        if study == FRESH:
            h = part("inputs")
            base, item, costs[study] = fresh(h, saved, sealed)
            decisions, variants = item["claims"], item["expressions"]
        else:
            old = claims["evidence"][study]
            h, base, variants = historical(study, old, actions, routes, expressions)
            require(digest(base) == old["source"], "changed previous stream")
            decisions = old["claims"]
            if saved is None:
                rows = base["records"]["request"]
                lines = owner.wire(h, {**base, "records": rows}, raw[study], tags[study])
                reports, costs[study] = reader.compare(lines, rows, variants, decisions)
            else:
                reports = saved["reports"]
            item = dict(reports=reports)
        rows = base["records"]["request"]
        reports = item["reports"]
        for t, r, pair in zip(h, rows, reports, strict=True):
            report_pair_checks.audit(t, r, pair, external=saved is None)
        if study == FRESH:
            item["comparison"] = summary(h, rows, variants, reports)
        elif study == prior.FRESH:
            item["opened"] = opened_claims(h, reports)
        item.update(source=digest(base), limits=dict(Counter(d["gap"] for d in reports if d["gap"])),
                    earlier_replies=[i for i, d in enumerate(decisions) if d["spoken"]],
                    earlier_limits=[i for i, r in enumerate(rows) if r["gap"] == "limit"],
                    questions=[i for i, d in enumerate(reports) if d["ask"]])
        evidence[study] = item
    if archived is not None:
        require(archived["evidence"] == evidence, "changed report comparison")
        costs = archived["costs"]
    return dict(evidence=evidence, semantic_sha256=digest(evidence), costs=costs)


def run(actions, routes, expressions, claims, *, saved):
    archive = json.loads(REPORT.read_bytes()) if saved else None
    if saved:
        require(archive["semantic_sha256"] == RESULT, "changed saved report pairs")
    report = assemble(actions, routes, expressions, claims, archived=archive)
    require(report["semantic_sha256"] == RESULT, "changed report pairs")
    return report


def display(report):
    sample = report["evidence"][FRESH]
    print("\nTwo reports per history. Conditional assignments only. Current authority unresolved.")
    print("method       strict/32   wrong   unscored   differences   false alarms if all trigger questions")
    for name, p in sample["comparison"]["policies"].items():
        print(f"{name:12} {len(p['strict']):9} {len(p['wrong']):7} {len(p['unscored']):10}"
              f" {len(p['different']):13} {len(p['false_alarm']):10}")
