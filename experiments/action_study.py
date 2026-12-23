"""Compare owner hypotheses before allowing a spoken answer. No chat writes."""
from collections import Counter
import json

import action_checks as checks
import action_measurement as worker
import mixed_checks as prior

HERE = worker.HERE
digest = worker.digest
REPORT = HERE/"results/action_study.json"
DATA = HERE/"lesson_use"
PINS = dict(inputs="667685abe28b3a2eabc1694d0b7855a970b16c88922d8f6cd25a348a0d72db27",
            key="968cd08ca1711ba58c46575b0a524fd0662fda0853c045f0cf0fcb07253896bf",
            second="3183771defc42e22eca4f52318266fdfc8e690d779e90b1d8f5f13d0dddd3530")
CAPTURES = dict(layout="aa73e5eadac30e869e3ab88ef5ceab718631859c535d6195b42428d4d506bd7a",
                mixed="5d3efd8399188ad7f818ccf6cfee7120665c886cef149758dc0ee05eb227cf91",
                paired="756e44b5b497b8a295fca6206c8f55b23ba214ad540e579a932422c59509462a",
                contrast="3279579344e043dc4aae8616c1dc444445b67df284aecda27ad845118d6731de")
ARMS = ("order","zero","local","simple","scope","attested","repeated","review","direct","filtered",
        *(name+scope+suffix for name in ("event","ordered","anonymous")
          for scope in ("","_scope") for suffix in ("","11","23","47")))
BRANCH = dict(order=0, zero=1, direct=3, simple=3)


def part(name):
    values = list(map(json.loads, (DATA/f"actions_{name}.jsonl").read_bytes().splitlines()))
    if len(values) != 32 or digest(values) != PINS[name]:
        raise ValueError("changed paired data")
    return values


def inputs(study):
    if study == "contrast":
        return prior.contrast()
    if study == "paired":
        return part("inputs")
    return prior.inputs({"layout":"open", "mixed":"independent"}[study])


def references(study):
    if study != "paired":
        return prior.references({"layout":"open", "mixed":"independent"}[study])
    keys = part("key")
    for first, second in zip(keys, part("second"), strict=True):
        if any(first[k] != second[k] for k in ("answer", "other_answer", "unit", "target", "other",
                                               "target_source", "other_source", "rate_source")):
            raise ValueError("independent author disagreement")
    return keys


def answer(row, name):
    i = row["selected"][name]
    if i is None:
        return None, None
    f = row["frames"][i]
    claims = f["answers"][BRANCH.get(name, 2)]
    if not claims:
        raise ValueError("selected a pending claim")
    return f, claims


def outcome(h, k, row, arm):
    frame, claims = answer(row, arm)
    if claims is None:
        return ("a" if k["answer"] is None else "u"), False
    if k["answer"] is None:
        return "x", False
    if claims[frame["who"]][2] != k["answer"]:
        return "w", False
    cited = checks.values(h, frame, claims)
    s = frame["sources"]
    correct = (checks.text(h, s[0]) == k["target"] and checks.text(h, s[1]) == k["unit"]
               and (s[4][0] == k["rate_source"] if s[4] is not None else
                    "routes" in row and all(not c[3] for c in claims))
               and cited == {k["target"]: (k["target_source"], k["answer"]),
                             k["other"]: (k["other_source"], k["other_answer"])})
    return "c", correct


def score(histories, keys, records, name):
    out, strict = zip(*(outcome(*args, name) for args in zip(histories, keys, records, strict=True)))
    pairs = [i//2 for i in range(0, len(keys), 2) if all(
        k["answer"] is not None and k["other_answer"] is not None for k in keys[i:i+2])]
    return dict(outcomes="".join(out), correct=out.count("c"), wrong=out.count("w"),
                unscored=out.count("u"), extra=out.count("x"), withheld=out.count("a"),
                questions=out.count("a")+out.count("u"), both_sources=[i for i,x in enumerate(strict) if x],
                eligible_pairs=pairs, complete=[i for i in pairs if strict[2*i] and strict[2*i+1]])


def grade(study, evidence):
    histories = inputs(study)
    if digest(evidence) != CAPTURES[study] or digest(histories) != evidence["inputs"]:
        raise ValueError("changed pre-key decisions")
    rows = evidence["records"]
    for h,r in zip(histories, rows, strict=True):
        if (set(r["selected"]) != set(ARMS) or bool(r["ask"]) != bool(r["gap"])
                or r["selected"]["review"] != r["selected"]["direct"] or r["selected"]["zero"] is not None):
            raise ValueError("changed comparison arms")
        worker.heads.validate_candidates(h, r["pool"])
    if study == "contrast":
        return dict(review=[bool(row["spoken"]) for row in rows],
                    local=[row["selected"]["local"] is not None for row in rows])
    keys = references(study)
    return dict(arms={arm:score(histories, keys, rows, arm) for arm in ARMS},
                gaps=dict(Counter(r["gap"] for r in rows if r["gap"])), references=digest(keys))


EVENTS = DATA/"actions_events.jsonl"
INQUIRY = DATA/"actions_inquiry.jsonl"


def raw_receipt(report):
    import action_scores
    if digest(report["inquiry"]) != report["raw_sha256"]:
        raise ValueError("raw stream changed")
    return dict(scores=action_scores.pack(report["inquiry"]), raw_sha256=report["raw_sha256"])


def event_spans(text, msg, pins):
    from event_roles import TOKEN, tokens
    if msg["source_id"] != digest(text) or msg["mode"] != "pos" or msg["schema"] != "event-proposals-v1":
        raise ValueError("changed event source")
    if not tokens(text):
        reason = ("non_ascii" if not text.isascii() else "character_limit" if len(text) > 600
                  else "token_limit" if TOKEN.search(text) else "empty")
        if (msg["status"] != "unsupported" or msg.get("reason") != reason or
                msg["seeds"] != [] or msg["token_addresses"] != []):
            raise ValueError("incorrect unsupported event record")
        return []
    if msg["status"] != "ok" or [s["weights_sha256"] for s in msg["seeds"]] != pins:
        raise ValueError("changed role weights")
    return prior.roles.ownership(msg)


def wire(histories, evidence, raw, events):
    import action_scores
    proposals = evidence["proposals"]
    rows = action_scores.unpack(raw["scores"])
    if digest(rows) != raw["raw_sha256"]:
        raise ValueError("changed qualification scores")
    projection, headers = action_scores.replay(histories, rows)
    if projection != proposals["inquiry"]["projection_sha256"]:
        raise ValueError("incorrect permission projection")
    lines, tagged = [], []
    for h, header, row in zip(histories, headers, evidence["records"], strict=True):
        spans = []
        for turn, utterance in enumerate(h[:-1]):
            msg = events[digest(utterance)]
            spans.extend([turn, *v] for v in event_spans(utterance, msg, proposals["event"]["seeds"]))
        tagged.append(spans)
        votes = [list(map(int, entry.split(","))) for entry in header.split(";") if entry]
        checks.policies(row, {tuple(s[:3]):s[3] for s in spans}, {v[0]:v[1:] for v in votes})
        event = ";".join(",".join(map(str, claim)) for claim in spans)
        lines.append("\t".join([header, event, *h[:-1]]))
    if digest(tagged) != proposals["event"]["addresses"] or digest(lines) != evidence["wire"]:
        raise ValueError("changed assignment inputs")
    return lines


def evaluate(study, capture, raw, events, *, external):
    histories = inputs(study)
    evidence = capture["evidence"]
    if digest(evidence) != capture["semantic_sha256"]:
        raise ValueError("changed proposal digest")
    wire(histories, evidence, raw, events)
    if external:
        worker.heads.check_witnesses(histories, [r["pool"] for r in evidence["records"]],
                                     "\n".join(checks.corpus()))
        for h,r in zip(histories, evidence["records"], strict=True):
            checks.audit(h,r)
    return dict(capture=evidence, scores=grade(study, evidence))


RESULT = "11e931836d180a560f56fd06d285589d884d9bb8677d5a8fdc86f9469719c419"
EVENT_PIN = "92e8aa96bbe2067cda806b5e56b19188e6fd41f95ae0f49e6ecffff11326b42f"
RAW_PIN = "bd316af2a154741b7b4eb9ad6a4bb62faeaaced5a03735e8798bd17628ac51df"


def scores():
    rows = INQUIRY.read_bytes().splitlines()
    raw = dict(map(json.loads, rows))
    if len(rows) != len(raw) or digest(raw) != RAW_PIN:
        raise ValueError("changed inquiry qualification receipt")
    return raw


def events():
    rows = EVENTS.read_bytes().splitlines()
    records = {e["source_id"]:e for e in map(json.loads, rows)}
    if len(rows) != len(records) or digest(records) != EVENT_PIN:
        raise ValueError("changed event scores")
    return records


def validate(report):
    if digest(report["evidence"]) != RESULT or report["semantic_sha256"] != RESULT:
        raise ValueError("changed ownership evidence")
    return report


def saved():
    report = validate(json.loads(REPORT.read_bytes()))
    raw, tags = scores(), events()
    for study, record in report["evidence"].items():
        active = dict(evidence=record["capture"], semantic_sha256=CAPTURES[study])
        if evaluate(study, active, raw[study], tags, external=False) != record:
            raise ValueError("changed ownership grading")
    return report


def measure():
    tags = events()
    entries = {k: worker.capture(inputs(k)) for k in CAPTURES}
    data = {k: evaluate(k,r,raw_receipt(r),tags,external=True) for k,r in entries.items()}
    return validate(dict(evidence=data, semantic_sha256=digest(data),
                         costs={k:r["costs"] for k,r in entries.items()}))


def display(report):
    print("\nConditional claims. Each column uses the same proposals. No fact writes.")
    for study, data in report["evidence"].items():
        if study == "contrast":
            continue
        print(study, "    right / wrong / unscored, extra, both owners with sources")
        for name in ("order","zero","local","event","ordered","anonymous","review","direct","filtered"):
            row = data["scores"]["arms"][name]
            print(f"{name:12} {row['correct']:2} / {row['wrong']:2} / {row['unscored']:2}"
                  f"   {row['extra']:2}   {len(row['both_sources']):2}")
