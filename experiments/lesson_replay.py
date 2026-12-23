"""Independent receipts for the lesson comparison. Only text crosses the chat boundary."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import system_evaluation as runner

HERE = Path(__file__).resolve().parent
HISTORIES = HERE/"lesson_use/histories.jsonl"
INPUT = "27717e69138fe79806568b47d17053aece1719fd43792479f81766db2302fa70"
PROFILES = (*runner.PROFILES, *runner.POINTERS, *runner.REVIEWED, *runner.LEARNED)
digest = runner.cases.suite.digest


def source():
    raw = HISTORIES.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != INPUT:
        raise ValueError("Changed lesson inputs")
    return list(map(json.loads, raw.splitlines()))


def observe(name, rows, reverse):
    started = perf_counter()
    proc = subprocess.run([sys.executable, "-B", str(HERE/"lesson_worker.py"), name],
                          input=json.dumps(rows[::-1] if reverse else rows), encoding="utf8",
                          check=True, stdout=subprocess.PIPE, env=dict(
                              os.environ, PYTHONIOENCODING="utf8", OMP_NUM_THREADS="1",
                              MKL_NUM_THREADS="1", HF_HUB_OFFLINE="1"))
    return json.loads(proc.stdout), round(perf_counter()-started, 4)


def check_capture(name, rows, plain, observer, reverse):
    """Check legacy parity, recorded turn boundaries and reset continuity."""
    replies, states, costs = plain
    if observer["name"] != name or observer["runtime"] != costs["runtime"]:
        raise ValueError("Changed assembly or runtime counters")
    trace = observer["lesson_trace"]
    captured = observer["rows"]
    if reverse:
        captured = captured[::-1]
    a, b, _ = runner.unpack({"lesson": rows}, captured)
    if a != replies or states != b:
        raise ValueError(f"Observation changed answers or states of {name}")
    resets = [r["reset"] for r in trace] + [observer["final_reset"]]
    if not all(r["cleared"] is True and r["after"] == resets[0]["after"] for r in resets):
        raise ValueError(f"Reset drift in {name}")
    for history, row, reset in zip(rows[::-1] if reverse else rows, trace, resets[1:], strict=True):
        if len(history) != len(row["turns"]) or row["turns"][-1]["state"] != reset["before"]:
            raise ValueError(f"Unaccounted turn or state in {name}")
    ordered = trace[::-1] if reverse else trace
    return dict(replies=digest(replies["lesson"]), states=digest(states["lesson"]),
                reset=digest(resets[0]["after"]), turns=digest([t["turns"] for t in ordered]),
                missing=observer["missing_evidence"])


# Decoder controls and measurement are independent of study keys.
SEAL = "81e720ef6f559da2ffe11a63ece9985f7c6050d3cf2c627c6978ace787385574"


def control_rows(rows, roles=None):
    """Role assistance has its own process. No role or family crosses into the raw pass."""
    exe = HERE/"rust_executor"/"target"/"release"/("lesson_controls.exe" if os.name == "nt" else "lesson_controls")
    command = [str(exe)]
    if roles is not None:
        command.append("names")
        rows = [[*role, *history] for role, history in zip(roles, rows, strict=True)]
    if any(any(c in field for c in "\t\n\r") for row in rows for field in row):
        raise ValueError("Unrepresentable message")
    lines = "".join("\t".join(row)+"\n" for row in rows)
    start = perf_counter()
    proc = subprocess.run(command, check=True, input=lines, encoding="utf8",
                          stdout=subprocess.PIPE, timeout=30)
    seconds = perf_counter()-start
    answers = [line.split("\t") for line in proc.stdout.splitlines()]
    if len(answers) != len(rows) or any(len(r) != (2 if roles else 3) for r in answers):
        raise ValueError("Incomplete control coverage")
    return answers, seconds


def controls(rows, roles):
    predictions, times = {}, {}
    for name, supplied in (("raw", None), ("names", roles)):
        forward, elapsed = control_rows(rows, supplied)
        backward, rev = control_rows(rows[::-1], supplied[::-1] if supplied else None)
        if backward[::-1] != forward:
            raise ValueError("Control depends on session order")
        predictions[name] = forward
        times[name] = [elapsed, rev]
    return predictions, times


CONTROL = "8ea7d02f36398a6b0ac53aa1980fb044301a414ad9e17536a568d29353bda534"
VIEWS = "227b7996bac68c83a8ddbafcbf7ffa1bbb6f5a6346d85ba91ed4e2f87c6f005f"
REPORT = HERE/"results"/"lesson_diagnostic.json"


def roles(rows, keys):
    import re
    supplied = []
    for row, key in zip(rows, keys, strict=True):
        people = {key["target"], key["other"]}
        order = list(dict.fromkeys(w for w in re.findall("[A-Z][a-z]+", row[-3]) if w in people))
        if len(order) != 2:
            raise ValueError("Unknown position-control name")
        supplied.append((*order, key["target"]))
    return supplied


def grade(rows, captures, control=None, views=None):
    """The caller must finish and seal all original workers before opening readings."""
    import lesson_grades as grades
    import lesson_writes
    seals = {name: captures[name][0] for name in PROFILES}
    if set(captures) != set(PROFILES) or digest(seals) != SEAL:
        raise ValueError("Changed lesson capture")
    histories, keys = grades.evidence.load()
    if histories != rows:
        raise ValueError("Changed lesson schedule")
    grades.evidence.check_readings(histories, keys)
    if control is None:
        control = controls(rows, roles(rows, keys))
    outputs, timing = control
    if digest(outputs) != CONTROL:
        raise ValueError("Changed control predictions")
    if views is None:
        import lesson_representation
        views = lesson_representation.measure(rows)
    if digest(views) != VIEWS:
        raise ValueError("Missing or changed source views")
    rivals = grades.rivals(keys, outputs)
    if any(row["a"]["changed"]+row["b"]["changed"] == 8 for row in rivals.values()):
        raise ValueError("A blind control solved the required changes")
    scores, costs = {}, {}
    for name in PROFILES:
        _, replies, trace, clocks = captures[name]
        scores[name] = grades.chat(keys, replies, trace)
        audit = lesson_writes.measure(rows, keys, replies, trace)
        incidents = audit.pop("incidents")
        audit["incident_digest"] = digest(incidents)
        audit["affected_rows"] = {kind: sorted({event["row"] for event in events})
                                  for kind, events in incidents.items()}
        scores[name]["write_audit"] = audit
        costs[name] = clocks
    data = dict(schema=1, inputs=INPUT, labels=grades.evidence.READING_SEAL, seals=seals,
                controls=rivals, raw_controls=outputs, representations=views,
                bag_ceiling=grades.information(rows, keys), assemblies=scores)
    return dict(evidence=data, semantic_sha256=digest(data), costs=costs, control_seconds=timing)


def measure(reverse=False):
    rows = source()
    captures = {}
    for name in PROFILES:
        print(f"Checking lesson history in {name}...", file=sys.stderr, flush=True)
        plain = runner.capture(name, {"lesson": rows}, reverse)
        observed, elapsed = observe(name, rows, reverse)
        seal = check_capture(name, rows, plain, observed, reverse)
        trace = observed["lesson_trace"]
        costs = dict(plain=plain[2], observed_seconds=elapsed, observed_peak=observed["peak_bytes"])
        captures[name] = seal, plain[0]["lesson"], trace[::-1] if reverse else trace, costs
    return validate(grade(rows, captures))


RESULT = "0d9d933d94bb153d54df07ebd25a03feb643c0974519f02c1cea0dcf29c0bf93"


def validate(report):
    data = report["evidence"]
    if (report["semantic_sha256"] != RESULT or digest(data) != RESULT
            or digest(data["seals"]) != SEAL or set(data["assemblies"]) != set(PROFILES)
            or set(report["costs"]) != set(PROFILES)):
        raise ValueError("Changed lesson diagnostic")
    return report


def saved():
    import lesson_grades as grades
    report = validate(json.loads(REPORT.read_bytes()))
    rows, keys = grades.evidence.load()
    grades.evidence.check_readings(rows, keys)
    grades.judgments()
    data = report["evidence"]
    if (rows != source() or grades.rivals(keys, data["raw_controls"]) != data["controls"]
            or grades.information(rows, keys) != data["bag_ceiling"]):
        raise ValueError("Changed lesson controls")
    return report


def display(report):
    data = report["evidence"]
    print("\nOpen lessons           Numeric 160     Extra/32    Questions    Unsupported owner links")
    for group in ("controls", "assemblies"):
        for name, row in data[group].items():
            tally = row["all"]
            links = row.get("write_audit", {}).get("counts", {}).get("unsupported_owner_links", 0)
            print(f'{name:20} {runner.tally(tally)} {tally["extra"]:6} {tally["question"]:12}'
                  f' {links if group == "assemblies" else "-":15}')
