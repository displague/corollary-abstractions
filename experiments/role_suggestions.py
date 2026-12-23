"""Compare frozen name proposals with grammar and unfiltered source roles."""
from collections import Counter
from hashlib import sha256
import json
import os
from time import perf_counter

import lesson_decisions as baseline
import lesson_replay as original
import mention_ewt as ewt
import native_measurement

ARM_NAMES = ("order", "target", "grammar", "seed11", "seed23", "seed47", "panel",
             "grammar_panel", "tie_break", "agreement")
digest = original.digest
REPORT = original.HERE/"results/role_suggestions.json"


def ownership(row):
    """Retain every upper-scoring proper-name candidate independently of action."""
    if row["status"] != "ok":
        return []
    voices = row["seeds"]
    if [s["seed"] for s in voices] != [11, 23, 47]:
        raise ValueError("changed neural proposal roster")
    result = []
    for token, *scores in zip(row["token_addresses"], *(s["token_logits"] for s in voices), strict=True):
        def strongest(v):
            other, proper, verb, bystander = v
            return proper > max(other, verb, bystander)
        bits = sum(1 << i for i, v in enumerate(scores) if strongest(v))
        result.append((token["start"], token["end"], bits))
    return result


def qualify(left, right):
    """Compare padded-mode, token, presence and winner decisions before the gate."""
    if (left["source_id"] != right["source_id"] or left["status"] != right["status"]
            or left["token_addresses"] != right["token_addresses"]):
        raise ValueError("changed neural source")
    if left["status"] != "ok":
        return 0.
    import numpy as np
    worst = 0.
    for a, b in zip(left["seeds"], right["seeds"], strict=True):
        if a["weights_sha256"] != b["weights_sha256"] or b["backend"] != "rust":
            raise ValueError("incomplete native inference")
        for field in ("mode_logits", "presence_logits", "token_logits"):
            x, y = np.asarray(a[field]), np.asarray(b[field])
            if x.shape != y.shape or not np.allclose(x, y, rtol=0, atol=right["trace"]["native_tolerance"]):
                raise ValueError("logit drift")
            if not np.array_equal(x.argmax(axis=-1), y.argmax(axis=-1)):
                raise ValueError("changed tag winner")
            worst = max(worst, float(np.abs(x-y).max()))
    if ownership(left) != ownership(right):
        raise ValueError("changed strict proper-name proposal")
    return worst


def encode(histories):
    import torch
    import event_proposals
    import quantity_native

    archive = ewt.ARCHIVE/"en_ewt-ud-train.conllu"
    if sha256(archive.read_bytes()).hexdigest() != ewt.PINS["train"]:
        raise ValueError("changed grammatical archive")
    lines = []
    rows = []
    worst = 0.
    counts = Counter()
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        start = perf_counter()
        cpu = event_proposals.EventProposals()
        worker = event_proposals.EventProposals(quantity_native.BINARY)
        ready = perf_counter()
        elapsed = Counter()
        for history in histories:
            if history[-1] != "Why?" or any(c in x for x in history for c in "\t\r\n"):
                raise ValueError("unexpected lesson protocol")
            sources = []
            for turn, text in enumerate(history[:-1]):
                source = digest([history[:turn+1], turn])
                options = dict(source_id=source, mode="pos")
                begin = perf_counter()
                observed = worker.propose(text, **options)
                middle = perf_counter()
                ref = cpu.propose(text, **options)
                elapsed["torch"] += perf_counter()-middle
                elapsed["rust"] += middle-begin
                worst = max(worst, qualify(ref, observed))
                counts[observed["status"]] += 1
                scores = ownership(observed)
                counts["tokens"] += len(scores)
                sources.extend((turn, a, b, bits) for a,b,bits in scores)
            rows.append(sources)
            addresses = ";".join(",".join(map(str, item)) for item in sources)
            lines.append("\t".join([addresses, *history[:-1]]))
        return (lines, dict(archive=ewt.PINS["train"], seeds=list(worker.pins),
                            counts=dict(counts), addresses=digest(rows)),
                dict(worst_delta=worst, setup_seconds=ready-start, library=worker.library_sha256,
                     seconds_by_backend=dict(elapsed), total_seconds=perf_counter()-start))
    finally:
        torch.set_num_threads(threads)


def read_variants(lines):
    binary = original.HERE/"rust_executor/target/release"/(
        "lesson_reasoning.exe" if os.name == "nt" else "lesson_reasoning")
    wire = ("\n".join(lines)+"\n").encode("utf8")
    raw, seconds, peak = native_measurement.execute(binary, wire, "roles", cwd=original.HERE.parent)
    records = [json.loads(line) for line in raw.splitlines()]
    if len(records) != len(lines):
        raise ValueError("lost comparison row")
    for row in records:
        if (len(row["choices"]) != len(ARM_NAMES)
                or set(row["choices"]) != set(range(len(row["readings"])))):
            raise ValueError("changed comparison roster")
    return records, dict(seconds=seconds, peak_bytes=peak)


def choices(records, arm):
    index = ARM_NAMES.index(arm)
    return [r["readings"][r["choices"][index]] for r in records]


def collect(histories):
    lines, proposals, inference = encode(histories)
    records, first = read_variants(lines)
    reverse, second = read_variants(lines[::-1])
    if records != reverse[::-1]:
        raise ValueError("changed proposal order")
    return records, proposals, dict(inference=inference, forward=first, backward=second)


REVIEW = "4f653e2d7848b7085cee9025b0033fceec842bfa68f60861f985b26094eb4894"
OPEN = "216db9db7b9d38bfb4b85ec194fc262caaa174c138e3dc16d8ab6f59d41b1b47"
LAYOUT = "111bd2d3b377fc26fc73ff6c8e015cfec5a1bf117c24a953c0be2019d5517019"
LAYOUT_FILES = {
    "inputs": "d7e1600eb590f5d6f79dc6c51156055a36874c36003ad32cd9a322fcbbd0b56e",
    "key": "af0575e4512c4a87382764f369c4b1b959c03c1775524cc9055757327f7991d3",
    "second": "798c77d2a2d7be18f6ca87d830bb3cf53658def4ca457e8cdfde9ef46a736053",
}


def layout(part):
    path = baseline.oracle.ROOT/("layout_"+part+".jsonl")
    records = list(map(json.loads, path.read_bytes().splitlines()))
    if len(records) != 12 or digest(records) != LAYOUT_FILES[part]:
        raise ValueError("changed independent layout input")
    return records


def check_layout():
    expected = layout("key")
    for key, reading in zip(expected, layout("second"), strict=True):
        if [key[k] for k in ("target", "other", "answer", "other_answer", "unit")] != reading[:5]:
            raise ValueError("layout interpretation changed")
    return expected


def reviewed():
    extra = json.loads((baseline.oracle.ROOT/"role_reviews.json").read_bytes())
    if digest(extra) != REVIEW:
        raise ValueError("changed independent endings")
    return {**baseline.reviews(), **extra}


def length_proposals(histories):
    """Cheap untrained rival. Give tied title tokens all three nominal votes."""
    import re
    lines = []
    for history in histories:
        addresses = []
        for t, message in enumerate(history[:-1]):
            titles = [m for m in re.finditer("[A-Za-z]+", message) if m[0].istitle()]
            lengths = sorted((len(m[0]) for m in titles), reverse=True)
            if len(lengths) >= 2:
                addresses.extend(f"{t},{m.start()},{m.end()},7" for m in titles if len(m[0]) >= lengths[1])
        lines.append("\t".join([";".join(addresses), *history[:-1]]))
    return lines


def layout_evidence(records, proposals):
    if digest([records, proposals]) != LAYOUT:
        raise ValueError("changed independent challenge responses")
    expected = check_layout()
    outcomes = {}
    for name in ARM_NAMES:
        rows = choices(records, name)
        if any(row != {"gap": "Unsupported"} for row in rows):
            raise ValueError("new layout response requires independent grading")
        outcomes[name] = dict(unsupported=len(rows), answered=0,
                              missed=sum(x["answer"] is not None for x in expected))
    return dict(files=LAYOUT_FILES, capture=LAYOUT, arms=outcomes, proposals=proposals)


def compare(histories, records, proposals, cheap):
    if digest(records) != OPEN:
        raise ValueError("changed open candidate trace")
    keys = baseline.oracle.load()[1]
    baseline.oracle.check_readings(histories, keys)
    judged = reviewed()
    results = {}
    for name in (*ARM_NAMES, "length"):
        selected = choices(cheap, "tie_break") if name == "length" else choices(records, name)
        result = baseline.grade_arm("order", histories, keys, selected, judged)
        for i in (*result["explained"], *result["requested_target"]):
            row = selected[i]
            answer = row["order"]["spoken"] if "order" in row else row["spoken"]
            if not all(judged[digest([histories[i], answer])][:2]):
                raise ValueError("independent rendered response disagrees")
        result["outcomes"] = [digest(row) for row in selected]
        results[name] = result
    original_control = baseline.saved()["evidence"]["arms"]["order"]
    if any(results["order"][k] != v for k, v in original_control.items()):
        raise ValueError("positional control drift")
    for row in results.values():
        row["gained"] = sorted(set(row["verified"]) - set(original_control["verified"]))
        row["lost"] = sorted(set(original_control["verified"]) - set(row["verified"]))
    return dict(schema=1, proposals=proposals, inputs=original.INPUT, arms=results,
                candidate_counts=[len(r["candidates"]) for r in records], raw=digest(records))


def measure():
    histories = original.source()
    records, proposals, costs = collect(histories)
    alternate, meta, costs["challenge"] = collect(layout("inputs"))
    simple, costs["length"] = read_variants(length_proposals(histories))
    data = compare(histories, records, proposals, simple)
    data.update(layout=layout_evidence(alternate, meta), discussion=REVIEW, length=digest(simple))
    return validate(dict(evidence=data, semantic_sha256=digest(data), costs=costs))


RESULT = "9d8c7a94e8c815f39698049a207b7c4dbf93146cd95e9f29deebcf9298f81afd"


def validate(report):
    if digest(report["evidence"]) != RESULT or report["semantic_sha256"] != RESULT:
        raise ValueError("changed early role results")
    return check_scores(report)


def saved():
    layout("inputs")
    check_layout()
    reviewed()
    return validate(json.loads(REPORT.read_bytes()))


def display(report):
    data = report["evidence"]
    print("\nEarly role evidence      Verified/160    Questions for target/32    Explained groups/8")
    for name in (*ARM_NAMES, "length"):
        arm = data["arms"][name]
        complete = sum(arm[k]["explained_groups"] for k in "ab")
        print(f'{name:20} {len(arm["verified"]):12} {len(arm["requested_target"]):24} {complete:22}')
    print("Separate layout challenge, all initial arms withheld on all 12, including 10 answerable.")


SCORES = original.HERE/"lesson_use/role_logits.jsonl"
SCORE_PIN = "70199cf74087e32868ffb06d870a9e0800fa32d89030cca7c687d0a4c9648aed"


def export_scores(destination, histories=None):
    """Once per distinct message. This POS reader has no cross-turn state."""
    import event_proposals
    import quantity_native
    import torch
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        reader = event_proposals.EventProposals(quantity_native.BINARY)
        if histories is None:
            histories = original.source()+layout("inputs")
        texts = {digest(t): t for h in histories for t in h[:-1]}
        with destination.open("x", encoding="utf8", newline="\n") as out:
            for key in sorted(texts):
                row = reader.propose(texts[key], source_id=key, mode="pos")
                if any(seed["backend"] != "rust" for seed in row["seeds"]):
                    raise ValueError("native score export unavailable")
                print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=out)
    finally:
        torch.set_num_threads(threads)


def check_scores(report):
    data = SCORES.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != SCORE_PIN:
        raise ValueError("changed role logits")
    by_source = {r["source_id"]: r for r in map(json.loads, data.splitlines())}
    for cases, evidence in ((original.source(), report["evidence"]["proposals"]),
                            (layout("inputs"), report["evidence"]["layout"]["proposals"])):
        inputs = []
        for history in cases:
            spans = []
            for turn, text in enumerate(history[:-1]):
                record = by_source[digest(text)]
                if [s["weights_sha256"] for s in record["seeds"]] != evidence["seeds"]:
                    raise ValueError("changed neural source weights")
                spans.extend((turn, a, b, votes) for a, b, votes in ownership(record))
            inputs.append(spans)
        if digest(inputs) != evidence["addresses"]:
            raise ValueError("score replay disagrees with native input")
    return report
