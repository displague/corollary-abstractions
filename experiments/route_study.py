"""ADR 0175. Score sealed readings without exposing labels to proposal generation."""
from collections import Counter
import json

import action_study as prior
import route_measurement as reader
from route_checks import audit_request, audit_routes, require

digest = prior.digest
DATA = prior.DATA
REPORT = prior.HERE/"results/route_study.json"
FRESH = "independent"
STUDIES = (*prior.CAPTURES, FRESH)
PINS = dict(inputs="23e25e4158e5852ae39c3e36daebf733910a84311276c122d2197352788e0862",
            key="0f656dd8621ca7aac2b880107911bf02211e63791dc4ea9156f8bd634b5d6fa3",
            second="dbcfb68e66c2124be275d39d74bbd020d070bd2f477905ec50501399f016b1de")
SEALED = "886646d49f8d2741459db9551fe1f240cc7f91ac3307f0ab9a3da08cdbb2255f"
EVENTS = "1cf55c6426f71e591928d2aa20aab4cc6c59f162bf15a07815b6e43c5954e7b5"
INQUIRY = "98f8383a4d3f974f053672fcd7c2d1bcca5b494a86ec2820fcfee3bff4fcb8a7"
RESULT = "351c7328cdb70fd3279fdc972342e68e464ad8e92752a38315d0db2fecfa5052"


def lines(name):
    return list(map(json.loads, (DATA/f"routes_{name}.jsonl").read_bytes().splitlines()))


def part(name):
    rows = lines(name)
    require(len(rows) == 32 and digest(rows) == PINS[name], "changed paired inputs or key")
    return rows


def references():
    keys = part("key")
    for a, b in zip(keys, part("second"), strict=True):
        require(all(a[field] == b[field] for field in (
            "target", "other", "answer", "other_answer", "unit", "rate_source",
            "target_source", "other_source")), "disputed reference")
    return keys


def receipts():
    rows = lines("events")
    events = {row["source_id"]:row for row in rows}
    require(len(events) == len(rows) and digest(events) == EVENTS, "event receipt drift")
    raw = json.loads((DATA/"routes_inquiry.json").read_bytes())
    require(digest(raw) == INQUIRY, "inquiry receipt drift")
    return raw, events


def route_match(h, k, pool, path):
    """Require unit, source turns and exact results before assigning either owner."""
    heads = pool["heads"]
    text = prior.checks.text
    if text(h, path["unit"]) != k["unit"]:
        return False
    rate = 1
    if path["rate"] is not None:
        addr = heads[path["rate"]]["number"]
        if addr[0] != k["rate_source"]:
            return False
        rate = int(text(h, addr))
    result = {}
    for idx, converted in zip(path["heads"], path["via"], strict=True):
        addr = heads[idx]["number"]
        result[addr[0]] = int(text(h, addr)) * (rate if converted else 1)
    return result == {k["target_source"]:k["answer"], k["other_source"]:k["other_answer"]}


def diagnose(histories, keys, records):
    usable, possible, top, linked, revised = [], [], [], [], []
    requests = {}
    for i, (h,k,row) in enumerate(zip(histories, keys, records, strict=True)):
        graph = row["routes"]
        if graph["review"] is not None:
            requests[str(i)] = graph["review"]["stop"]
        if k["answer"] is None or k["other_answer"] is None:
            continue
        usable.append(i)
        hits = {j for j,path in enumerate(graph["paths"]) if route_match(h,k,row["pool"],path)}
        if hits:
            possible.append(i)
        for field, ids in (("top",top), ("initial",linked), ("selected",revised)):
            if graph[field] in hits:
                ids.append(i)
    return dict(usable=usable, oracle=possible, top=top, linked=linked, revised=revised,
                requests=requests)


def delta(before, after):
    old, new = set(before["both_sources"]), set(after["both_sources"])
    return dict(gains=sorted(new-old), losses=sorted(old-new),
                transitions=dict(Counter(a+b for a,b in zip(
                    before["outcomes"], after["outcomes"], strict=True))))


def grade(study, histories, records):
    if study == "contrast":
        return {mode:[bool(row["spoken"]) for row in rows] for mode,rows in records.items()}
    keys = references() if study == FRESH else prior.references(study)
    arms = {mode:{arm:prior.score(histories,keys,rows,arm) for arm in prior.ARMS}
            for mode,rows in records.items()}
    changes = {f"{a}_{b}":delta(arms[a]["review"],arms[b]["review"])
               for a,b in (("actions","routes"),("routes","request"),("actions","request"))}
    gaps = {mode:dict(Counter(row["gap"] for row in rows if row["gap"]))
            for mode,rows in records.items()}
    return dict(arms=arms, changes=changes, gaps=gaps, references=digest(keys),
                paths=diagnose(histories,keys,records["request"]))


def compact(evidence, fresh):
    """Store differences against the frozen reader and then the no-request arm."""
    records = evidence["records"]
    data = {}
    if fresh:
        data["base"] = {**evidence, "records":records["actions"]}
    for before, after in (("actions","routes"), ("routes","request")):
        data[after] = [{k:v for k,v in row.items() if k not in old or v != old[k]}
                       for old,row in zip(records[before],records[after],strict=True)]
    return data


def expand(encoded, baseline):
    base = encoded["base"] if baseline is None else baseline
    records = {"actions":base["records"]}
    for before, after in (("actions","routes"), ("routes","request")):
        records[after] = [{**old,**patch} for old,patch in zip(
            records[before],encoded[after],strict=True)]
    return {**base,"records":records}


def evaluate(study, evidence, baseline, raw, events, *, external):
    fresh = study == FRESH
    histories = part("inputs") if fresh else prior.inputs(study)
    packed = compact(evidence, fresh)
    require(expand(packed, baseline) == evidence, "frozen reader or proposal drift")
    require(digest(histories) == evidence["inputs"], "unpaired histories")
    if fresh:
        require(digest(evidence) == SEALED, "changed sealed decisions")
    records = evidence["records"]
    for mode in reader.MODES:
        rows = records[mode]
        prior.wire(histories, {**evidence,"records":rows}, raw, events)
        for h,row in zip(histories,rows,strict=True):
            require(set(row["selected"]) == set(prior.ARMS)
                    and row["selected"]["review"] == row["selected"]["direct"]
                    and row["selected"]["zero"] is None
                    and bool(row["ask"]) == bool(row["gap"]), "changed comparison arms")
            if mode != "actions":
                if not external:
                    audit_routes(h,row)
                audit_request(h,row)
            if external:
                prior.checks.audit(h,row)
        if external and mode == "actions":
            prior.worker.heads.check_witnesses(histories, [r["pool"] for r in rows],
                                              "\n".join(prior.checks.corpus()))
    for old, new, revised in zip(*(records[m] for m in reader.MODES), strict=True):
        require(old["pool"] == new["pool"] == revised["pool"], "different head evidence")
        require(new["routes"]["paths"] == revised["routes"]["paths"] and
                new["routes"]["review"] is None and
                (revised["routes"]["review"] is not None or new == revised),
                "changed route comparison")
    return dict(capture=packed, digest=digest(evidence), scores=grade(study,histories,records))


def assemble(previous, *, archived=None, sealed=None):
    prior.validate(previous)
    raw, tags = prior.scores(), prior.events()
    fresh_raw, fresh_tags = receipts()
    data, costs = {}, {}
    for study in STUDIES:
        fresh = study == FRESH
        base = None if fresh else previous["evidence"][study]["capture"]
        stream, events = (fresh_raw, fresh_tags) if fresh else (raw[study], tags)
        if archived is not None:
            evidence = expand(archived["evidence"][study]["capture"], base)
        elif fresh:
            sample = sealed if sealed is not None else reader.capture(part("inputs"))
            require(prior.raw_receipt(sample) == stream, "different fresh neural proposals")
            evidence = sample["evidence"]
            costs[study] = sample["costs"]
        else:
            wire = prior.wire(prior.inputs(study), base, stream, events)
            rows, clocks = reader.compare(wire)
            evidence = {**base,"records":rows}
            costs[study] = dict(modes=clocks)
        data[study] = evaluate(study,evidence,base,stream,events,external=archived is None)
    if archived is not None:
        require(data == archived["evidence"], "changed route grading")
        costs = archived["costs"]
    return dict(evidence=data, costs=costs, semantic_sha256=digest(data))


def run(previous, *, saved):
    archived = json.loads(REPORT.read_bytes()) if saved else None
    if saved:
        require(archived["semantic_sha256"] == RESULT, "changed route summary")
    result = assemble(previous, archived=archived)
    require(result["semantic_sha256"] == RESULT, "changed route study")
    return result


def display(report):
    print("\nQuantity routes, conditional. Both owners, sources and unit required.")
    print("study          frozen  routes  request  wrong units or bindings / wrong values / extra / questions")
    for study, entry in report["evidence"].items():
        if study == "contrast":
            continue
        arms = entry["scores"]["arms"]
        hits = [len(arms[m]["review"]["both_sources"]) for m in reader.MODES]
        result = arms["request"]["review"]
        print(f"{study:13} {hits[0]:7} {hits[1]:7} {hits[2]:8} "
              f" {result['correct']-hits[2]} / {result['wrong']} / {result['extra']} / {result['questions']}")
