"""Independent projection of native claims. A label is never used to fill a binding."""
from collections import Counter
import json
import statistics
import subprocess
import os
from time import perf_counter

import lesson_evidence as oracle
import lesson_grades as grades
import lesson_replay as originals


def witness(history, inputs, claim):
    """Attach the session envelope to every span from one atomic worker reply."""
    episode = oracle.episode_id(history)

    def locate(raw):
        turn, start, end = raw
        record = dict(turn=turn, start=start, end=end, text=history[turn][start:end],
                      revision=0, episode=episode)
        oracle.check_address(history, episode, record)
        return record

    target, unit, divisor, source, output, result = map(locate, inputs)
    assignments = []
    for raw in claim["both"]:
        person, reference, mapping, mark, amount, local_unit, answer = raw
        person, reference, mark, amount, local_unit = map(locate, (person, reference, mark, amount, local_unit))
        lesson = None
        if mapping is not None:
            alias, definition = map(locate, mapping)
            lesson = dict(alias=alias, mark=definition)
        assignments.append(dict(person=person["text"], use=reference["text"].casefold(),
            mark=mark["text"].casefold(), amount=int(amount["text"]), answer=answer,
            assignment=dict(person=person, reference=reference), lesson=lesson,
            marked_amount=dict(mark=mark, amount=amount, unit=local_unit)))
    i = claim["who"]
    oracle.require(type(i) is int and i in (0, 1) and len(assignments) == 2, "invalid owner index")
    a, b = assignments[i], assignments[1-i]
    oracle.require(a["person"] == target["text"], "wrong question reference")
    return dict(episode=episode, revision=0, status="supported", target=target["text"],
                other=b["person"], amount=a["amount"], other_amount=b["amount"],
                answer=a["answer"], other_answer=b["answer"], source=source["text"],
                unit=result["text"], divisor=int(divisor["text"]), output=int(output["text"]),
                question=dict(target=target, unit=unit),
                rate=dict(divisor=divisor, source=source, output=output, unit=result),
                assignments=assignments, missing=[])


def accepted(history, key, w):
    # The source writer's list order is private. Compare links as a set by identity.
    ordered = dict(w, assignments=sorted(w["assignments"], key=lambda x: x["person"]))
    expected = dict(key, assignments=sorted(key["assignments"], key=lambda x: x["person"]))
    try:
        oracle.verify_witness(history, expected, ordered)
    except oracle.EvidenceError:
        return False
    return True


WHY = "0f0782e497d19db685f605868121fdaa46ed3268a1f312b2d1ab7b5b3f4024c0"
REPORT = originals.HERE/"results/lesson_decisions.json"
ARMS = ("first", "review", "order")
digest = originals.digest


RESULT = "5969901bbcb3c0ffdd0feaa3f8b2515f4d75f54cd5907bc9935cc99571c190bd"


def validate(report):
    if report["semantic_sha256"] != RESULT or digest(report["evidence"]) != RESULT:
        raise ValueError("native lesson results changed")
    return report


def saved():
    reviews()
    return validate(json.loads(REPORT.read_bytes()))


def display(report):
    print("\nOpen Rust diagnostic   Numeric 160     Extra/32    Claims verified    Questions for target/32")
    for name, row in report["evidence"]["arms"].items():
        print(f'{name:20} {originals.runner.tally(row["all"])} {row["all"]["extra"]:6}'
              f' {len(row["verified"]):16} {len(row["requested_target"]):23}')
    print("Positional agreement can explain these open results. No chat activation.")


def reviews():
    data = json.loads((oracle.ROOT/"why_reviews.json").read_bytes())
    oracle.require(digest(data) == WHY, "changed blind review")
    return data


def peak_bytes(proc):
    """Peak working set of this worker only. Leave unavailable OS counters null."""
    if os.name != "nt":
        return None
    import ctypes as c
    from ctypes import wintypes as w

    class Memory(c.Structure):
        _fields_ = [("size", w.DWORD), ("faults", w.DWORD),
                    ("peak", c.c_size_t), ("others", c.c_size_t * 7)]

    counters = Memory()
    query = c.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [w.HANDLE, c.POINTER(Memory), w.DWORD]
    if not query(int(proc._handle), c.byref(counters), c.sizeof(counters)):
        raise c.WinError()
    return counters.peak


def replay(histories):
    """Only raw turns through the question enter the Rust process."""
    if any(not h or h[-1] != "Why?" or any(c in x for x in h for c in "\t\r\n") for h in histories):
        raise ValueError("invalid lesson transport")
    wire = "".join("\t".join(h[:-1])+"\n" for h in histories).encode()
    exe = "lesson_reasoning.exe" if os.name == "nt" else "lesson_reasoning"
    binary = originals.HERE/"rust_executor/target/release"/exe
    start = perf_counter()
    with subprocess.Popen([str(binary)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            raw, _ = proc.communicate(input=wire, timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        elapsed = perf_counter()-start
        if proc.returncode:
            raise ValueError("native lesson failure")
        peak = peak_bytes(proc)
    outputs = [json.loads(line) for line in raw.splitlines()]
    if len(outputs) != len(histories):
        raise ValueError("lost native reply")
    records = [row["record"] for row in outputs]
    decisions = [r.pop("decision_ns") for r in records if "decision_ns" in r]

    def timing(samples):
        xs = sorted(samples)
        return dict(n=len(xs), p50_us=statistics.median(xs)/1000, p95_us=xs[(95*len(xs)-1)//100]/1000)

    return records, dict(batch_seconds=elapsed, peak_bytes=peak,
        worker=timing([r["elapsed_ns"] for r in outputs]),
        adjudication={arm: timing(lane) for arm, lane in zip(ARMS, zip(*decisions, strict=True), strict=True)})


def grade_arm(arm, histories, keys, records, judged):
    values, counters, verified, explained, targeted = [], Counter(), [], [], []
    for i, (history, key, row) in enumerate(zip(histories, keys, records, strict=True)):
        if "gap" in row:
            counters["gap_"+row["gap"]] += 1
            request = row["gap"] == "meaning"
            cited = False
            if request:
                for ref in key["missing"]:
                    s = ref["reference"]
                    if row["at"] == [s["turn"], s["start"], s["end"]]:
                        cited = True
                        if ref["person"]["text"] == key["target"]:
                            targeted.append(i)
                if not cited:
                    counters["wrong_request"] += 1
            values.append((None, None, None, request, cited, False))
            continue
        result = row[arm]
        counters[result["stop"]] += 1
        for field in ("requests", "checks", "changed_store"):
            counters[field] += int(result[field])
        counters["pending"] += len(result["pending"])
        counters["excluded"] += len(result["excluded"])
        claim = result["claim"]
        if claim is None:
            values.append((None, None, None, result["spoken"][0].endswith("?"), False, False))
            continue
        oracle.require(result["stop"] == "Equivalent" and not result["pending"], "premature answer")
        evidence = witness(history, row["inputs"], claim)
        valid = accepted(history, key, evidence)
        if valid:
            verified.append(i)
        review = judged.get(digest([history, result["spoken"]]))
        support = bool(valid and review and all(review[:2]))
        if support:
            explained.append(i)
        values.append((evidence["answer"], evidence["unit"], evidence["amount"], False, False, support))
    report = grades.evaluate(keys, values)
    report.update(counters=dict(counters), verified=verified, explained=explained,
                  requested_target=targeted)
    for writer in "ab":
        groups = [[i for i, k in enumerate(keys) if k["writer"] == writer and k["index"] == j]
                  for j in range(4)]
        report[writer]["explained_groups"] = sum(all(
            i in explained if keys[i]["answer"] is not None else i in targeted for i in group
        ) for group in groups)
    return report


def grade(histories, records):
    full, keys = oracle.load()
    oracle.require(full == histories, "changed schedule")
    oracle.check_readings(full, keys)
    judged = reviews()
    reports = {arm: grade_arm(arm, full, keys, records, judged) for arm in ARMS}
    return dict(schema=1, inputs=originals.INPUT, readings=oracle.READING_SEAL, reviews=WHY,
                records_sha256=digest(records), rows=[digest(r) for r in records], arms=reports,
                identical_claims=sum(r["order"]["claim"] == r["review"]["claim"]
                                     for r in records if "gap" not in r))


def measure(reverse=False):
    rows = originals.source()
    records, first = replay(rows[::-1] if reverse else rows)
    other, second = replay(rows if reverse else rows[::-1])
    oracle.require(records == other[::-1], "history order changed native interpretation")
    evidence = grade(rows, other if reverse else records)
    return validate(dict(evidence=evidence, semantic_sha256=digest(evidence),
                         costs=[first, second], reverse=reverse))
