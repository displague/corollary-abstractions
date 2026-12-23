"""Replay and score the complete expression comparison in the common runner."""
from collections import Counter
import json

import expression_checks as checks
import expression_grading as grader
import expression_measurement as reader
import route_study as previous
from route_checks import require, audit_request, audit_routes

owner = previous.prior
DATA = owner.DATA
REPORT = reader.HERE/"results/expression_study.json"
FRESH = "expressions"
STUDIES = (*previous.STUDIES,FRESH)
digest = reader.digest
PINS = dict(inputs="59fdf517f91357f30793bce2b44fd2e57a1942795f6b00289f6fa428cc92d99d",
            key="6e4af101a53d5e64337785f0764683e01ca8299c2f6ea1ea2dca9fc1c6c2c31c",
            second="0416a9e32ff4bdb2074997e55216bac24d7403f6d9bdb4335dc74a7a98e73e82")
BLOCK = "6e029c3f799c357087fbabde6c1c67382b16a5f3e7d345b6b2c0b4ffaf814630"
EVENTS = "104ee6c13932f3e07b3a571edad89169647de7ec8231f9b71cae838061e4bd34"
RAW = "f4011dc3bdffcd657abec206d3bf9e86e32013ee915f214facf57b6a37801e5d"
RESULT = "7bd0238056d7e792740069183e317a931b8c804c3e96cf4cdb5640dcc0530ea6"


def lines(name):
    return list(map(json.loads, (DATA/f"units_{name}.jsonl").read_bytes().splitlines()))


def part(name):
    items = lines(name)
    require(len(items)==32 and digest(items)==PINS[name], "changed expression inputs or key")
    return items


def streams():
    raw,events = owner.scores(), owner.events()
    raw[previous.FRESH], older = previous.receipts()
    tags = {study:events for study in owner.CAPTURES}
    tags[previous.FRESH] = older
    rows = lines("events")
    fresh = {row["source_id"]:row for row in rows}
    raw[FRESH] = json.loads((DATA/"units_inquiry.json").read_bytes())
    require(len(rows)==len(fresh) and digest(fresh)==EVENTS and digest(raw[FRESH])==RAW,
            "changed neural streams")
    tags[FRESH] = fresh
    return raw, tags


def inputs(study):
    if study == FRESH:
        return part("inputs")
    return previous.part("inputs") if study == previous.FRESH else owner.inputs(study)


def references(study):
    if study == FRESH:
        return grader.read_verified(part("key"),part("second"))
    return previous.references() if study == previous.FRESH else owner.references(study)


def unpack(study, data, actions, routes):
    if study == FRESH:
        return previous.expand(data["baseline"],None)
    baseline = None if study == previous.FRESH else actions["evidence"][study]["capture"]
    return previous.expand(routes["evidence"][study]["capture"], baseline)


def diagnose(histories, keys, rows, variants):
    """Post-hoc term-only probe. Neither values nor owner role accuracy."""
    results = {}
    for arm in checks.ARMS:
        words = []
        for h,r,v in zip(histories,rows,variants,strict=True):
            addr = checks.term(r,v,arm)
            words.append(None if addr is None else owner.checks.text(h,addr))
        letters = ["u" if w is None else "x" if k["answer"] is None else
                   "c" if w==k["unit"] else "f" for w,k in zip(words,keys,strict=True)]
        results[arm] = dict(counts=dict(Counter(letters)),outcomes="".join(letters))
    return results


def grade(study,h,rows,variants):
    if study=="contrast":
        return dict(replies=[bool(v["spoken"]) for v in variants])
    keys = references(study)
    return dict(**grader.score(h,keys,rows,variants),references=digest(keys),
                gaps=dict(Counter(row["gap"] for row in rows if row["gap"])),
                diagnostic=diagnose(h,keys,rows,variants))


def verify_base(h, base, raw, tags, external):
    require(base["inputs"]==digest(h), "unpaired expression data")
    for name in reader.previous.MODES:
        rows = base["records"][name]
        owner.wire(h,{**base,"records":rows},raw,tags)
        if external and name=="actions":
            reader.worker.heads.check_witnesses(h, [r["pool"] for r in rows],
                                                "\n".join(owner.checks.corpus()))
        for history,row in zip(h,rows,strict=True):
            if name!="actions":
                if not external:
                    audit_routes(history,row)
                audit_request(history,row)
            if external:
                owner.checks.audit(history,row)


def assemble(actions, routes, *, archived=None, sealed=None):
    owner.validate(actions)
    require(routes["semantic_sha256"] == digest(routes["evidence"]) == previous.RESULT,
            "changed route precedent")
    reader.frozen()
    raw,tags = streams()
    evidence, costs = {}, {}
    for study in STUDIES:
        h = inputs(study)
        fresh = study==FRESH
        saved = archived["evidence"][study] if archived is not None else None
        data = {}
        if fresh and saved is None:
            sample = sealed if sealed is not None else reader.capture(h)
            require(owner.raw_receipt(sample)==raw[study], "permission stream drift")
            base = sample["evidence"]["base"]
            variants = sample["evidence"]["expressions"]
            costs[study] = sample["costs"]
        else:
            base = unpack(study,saved,actions,routes)
            if saved is not None:
                variants = saved["expressions"]
            else:
                rows = base["records"]["request"]
                wire = owner.wire(h,{**base,"records":rows},raw[study],tags[study])
                variants, costs[study] = reader.compare(wire,rows)
        if fresh:
            require(digest(dict(weights=reader.PIN,base=base,expressions=variants))==BLOCK,
                    "changed sealed predictions")
            verify_base(h,base,raw[study],tags[study],saved is None)
            data["baseline"] = previous.compact(base,True)
            require(unpack(study,data,actions,routes)==base, "lossy baseline")
        rows = base["records"]["request"]
        drift = max(checks.audit(t,r,v,external=saved is None)
                    for t,r,v in zip(h,rows,variants,strict=True))
        if saved is None:
            costs[study]["max_edge_delta"]=drift
        data.update(expressions=variants, source=digest(base), scores=grade(study,h,rows,variants))
        evidence[study] = data
    if archived is not None:
        require(archived["evidence"]==evidence,"changed expression grading")
        costs = archived["costs"]
    return dict(evidence=evidence, semantic_sha256=digest(evidence), costs=costs)


def run(actions, routes, *, saved):
    archive = json.loads(REPORT.read_bytes()) if saved else None
    if saved:
        require(archive["semantic_sha256"]==RESULT, "changed expression summary")
    report = assemble(actions,routes,archived=archive)
    require(report["semantic_sha256"]==RESULT, "changed expression comparison")
    return report


def display(report):
    print("\nComplete units and owners. Strict hits under the fixed primary owner policy.")
    print("study           word   shared   neural   guarded   agreement   guarded questions")
    for name,item in report["evidence"].items():
        if name=="contrast":
            continue
        rows = item["scores"]["policies"]["review"]
        print(f"{name:14} {rows['token']['strict']:5} {rows['text']['strict']:8}"
              f" {rows['panel']['strict']:8} {rows['guarded']['strict']:9}"
              f" {rows['agreement']['strict']:11} {rows['guarded']['questions']:19}")
