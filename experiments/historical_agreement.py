"""Convert observed replies to unlabelled, typed and source-addressed proposals."""
from contextlib import contextmanager
from hashlib import sha256
import json
import native_measurement
from unittest.mock import patch

import intermediate_replay as mid

cases = mid.cases
digest = cases.suite.digest
FROZEN = mid.RESULTS/"historical_proposals.tsv"
REPORT = mid.RESULTS/"historical_agreement.json"
MID = "9fe51511f331fdea35603da307d9b50e068ad22ae7dad86b554665cf7f6400df"


def proposal(raw, reply):
    value = cases.public.extract(reply)
    return dict(input_sha256=mid.text_hash(raw), reply_sha256=mid.text_hash(reply),
                value=None if value is None else str(value),
                value_type="unparsed" if value is None else "boolean" if isinstance(value, str) else "number")


def project(stream, raw, reply):
    if len(raw) != 1 or len(reply) != 1:
        raise ValueError("Not a standalone question")
    stream.append(proposal(raw[0], reply[0]))


@contextmanager
def endpoint_streams():
    """Observe the existing pinned comparison without replacing the readers."""
    import role_chat
    from contender_replay import runner
    earlier = role_chat.Chat.reply
    assembled = runner.capture
    streams = {arm: [] for arm in mid.ROSTER[:2]}
    count = sum(n for _, n, _ in cases.public.PINS.values())
    seen_reset = False

    def before(chat, raw, *args, **kwargs):
        nonlocal seen_reset
        output = earlier(chat, raw, *args, **kwargs)
        # The historical harness warms up before the first reset, then issues
        # exactly one message per reset. Input and output hashes are checked below.
        if seen_reset and len(streams["v028"]) < count:
            streams["v028"].append(proposal(raw, output))
        seen_reset = raw == "reset"
        return output

    def after(name, groups, reverse):
        if name != "composed" or reverse or list(groups) != list(cases.public.PINS):
            raise ValueError("Unexpected composed schedule")
        result = assembled(name, groups, reverse)
        for task in groups:
            for question, answer in zip(groups[task], result[0][task], strict=True):
                project(streams["composed"], question, answer)
        return result

    with patch.object(role_chat.Chat, "reply", before), patch.object(runner, "capture", after):
        yield streams
    if any(len(stream) != count for stream in streams.values()):
        raise ValueError("Incomplete endpoint observations")


def typed(item):
    code = {"boolean": "b", "number": "n", "unparsed": "-"}[item["value_type"]]
    value = item["value"]
    if (value is None) != (code == "-") or (value is not None and any(c in value for c in "\t\r\n")):
        raise ValueError("Invalid endpoint type")
    return code+(value or "")


def freeze(endpoints, history):
    """No dataset name, gold, grade, or row ordinal in the TSV."""
    evidence = history["evidence"]
    if digest(evidence) != MID or history["semantic_sha256"] != MID:
        raise ValueError("Intermediate replay changed")
    streams = dict(endpoints)
    for arm in mid.ARMS:
        records = history["proposals"][arm]
        if digest(records) != evidence["proposal_sha256"][arm]:
            raise ValueError("Intermediate proposal changed")
        streams[arm] = [row for task in cases.public.PINS for row in records[task]]
    questions = (q for task in cases.public.PINS for q, _ in cases.public.cases(task))
    lines = []
    for raw, *items in zip(questions, *(streams[k] for k in mid.ROSTER), strict=True):
        source = mid.text_hash(raw)
        if any(row["input_sha256"] != source for row in items):
            raise ValueError("Mismatched historical source")
        lines.append("\t".join([source]+[row["reply_sha256"]+":"+typed(row) for row in items]))
    return ("\n".join(lines)+"\n").encode("ascii")


def capture():
    with endpoint_streams() as endpoints:
        prior = mid.endpoints.measure()
    history = mid.measure()
    store = freeze(endpoints, history)
    history.pop("proposals")
    return prior, history, store

STREAM = "259feea47c6fc2ad0653ad2c8e9c77a175903f81a4b5cd4db26d0dfb711ab28c"


def execute(wire):
    import os

    exe = "historical_agreement.exe" if os.name == "nt" else "historical_agreement"
    binary = mid.RESULTS.parent/"rust_executor/target/release"/exe
    raw, elapsed, peak = native_measurement.execute(binary, wire)
    records, clocks = [], []
    for line in raw.decode("ascii").splitlines():
        *fields, ns = line.split("\t")
        records.append(fields)
        clocks.append(int(ns))
    clocks.sort()
    return records, dict(batch_seconds=elapsed, peak_bytes=peak, rows=len(records),
                         p50_us=clocks[len(clocks)//2]/1000, p95_us=clocks[(95*len(clocks)-1)//100]/1000)


def check_wire(wire):
    if sha256(wire).hexdigest() != STREAM:
        raise ValueError("historical proposal drift")


def verify_decision(line, native):
    source, *fields = line.split("\t")
    if len(fields) != len(mid.ROSTER) or len(source) != 64:
        raise ValueError("invalid proposal roster")
    values = [v.split(":")[1] for v in fields]
    votes = [v for v in values if v != "-"]
    unique = set(votes)
    first = str(values.index(votes[0])) if len(unique) == 1 else "-"
    all_six = first if len(votes) == len(mid.ROSTER) else "-"
    stop = "Empty" if not votes else "NoEvidence" if len(unique) > 1 else "Equivalent"
    if native != [str(len(votes)), str(len(unique)), str(int(bool(votes))), first, first, all_six, stop]:
        raise ValueError("independent typed control and native review disagree")
    return values


def contrasts(codes, earlier):
    result = {}
    for name, baseline in earlier.items():
        cells = {task: cases.transitions(baseline[task], codes[task]) for task in cases.public.PINS}
        gained = lost = 0
        for row in cells.values():
            changes = row["counts"]
            gained += changes.get("u>c", 0)+changes.get("w>c", 0)
            lost += changes.get("c>u", 0)+changes.get("c>w", 0)
        result[name] = dict(tasks=cells, gained=gained, lost=lost,
                            language_coverage=mid.endpoints.covered(cases.LANGUAGE, baseline, codes))
    return dict(codes=codes, totals=cases.totals(codes), versus=result)


def comparison(wire, records, history, *, live):
    from collections import Counter
    from fractions import Fraction

    check_wire(wire)
    if history["semantic_sha256"] != MID or digest(history["evidence"]) != MID:
        raise ValueError("Changed intermediate record")
    expected_status = {arm: "withheld_unsafe" if arm == "open_quorum" else "research_only"
                       for arm in mid.ARMS}
    if history["eligibility"] != expected_status:
        raise ValueError("Changed historical eligibility")
    endpoints, expected = mid.anchors()
    evidence = history["evidence"]
    by_task = evidence["comparison"]["tasks"]
    all_codes = {voice: {task: by_task[task]["codes"][voice] for task in cases.public.PINS}
                 for voice in mid.ROSTER}
    if (mid.analyze(all_codes) != evidence["comparison"] or
            any(all_codes[name] != codes for name, codes in endpoints.items()) or
            any(evidence["reproduced_outputs"][arm][task] != row["outputs_sha256"]
                for arm in mid.ARMS for task, row in expected[arm].items())):
        raise ValueError("Historical receipts and reconstructed results disagree")
    outcomes = {k: {} for k in ("immediate", "rechecked", "six", "fallback_old", "fallback_scope")}
    stops = Counter()
    cursor = 0
    lines = wire.decode("ascii").splitlines()
    if len(records) != len(lines):
        raise ValueError("Lost or duplicated native decision")
    for task, (_, count, _) in cases.public.PINS.items():
        gold = cases.public.cases(task) if live else None
        for k in outcomes:
            outcomes[k][task] = ""
        for i in range(count):
            native = records[cursor]
            values = verify_decision(lines[cursor], native)
            codes = [all_codes[name][task][i] for name in mid.ROSTER]
            if live:
                raw, answer = gold[i]
                if not lines[cursor].startswith(mid.text_hash(raw)+"\t"):
                    raise ValueError("Misaligned task")
                for value, code in zip(values, codes, strict=True):
                    guess = None if value == "-" else value[1:] if value[0] == "b" else Fraction(value[1:])
                    if code != ("u" if guess is None else "c" if guess == answer else "w"):
                        raise ValueError("Typed proposal disagrees with original grade")
            cursor += 1
            stops[native[6]] += 1
            for lane, index in zip(("immediate", "rechecked", "six"), native[3:6], strict=True):
                outcomes[lane][task] += "u" if index == "-" else codes[int(index)]
            for control, backup in (("fallback_old", 0), ("fallback_scope", 2)):
                outcomes[control][task] += codes[backup] if codes[1] == "u" else codes[1]
    if cursor != len(lines):
        raise ValueError("Partial replay")
    return dict(schema=1, streams=STREAM, intermediate=MID, stops=dict(stops),
                native=digest(records), controls={k: contrasts(v, endpoints) for k, v in outcomes.items()})


def grade(wire, history):
    check_wire(wire)
    records, first = execute(wire)
    rev, second = execute(b"".join(reversed(wire.splitlines(keepends=True))))
    if records != rev[::-1]:
        raise ValueError("Native agreement depends on case order")
    evidence = comparison(wire, records, history, live=True)
    return dict(evidence=evidence, semantic_sha256=digest(evidence), decisions=records,
                costs=[first, second], history=history)


RESULT = "64fd418fcbad6461d844aaf63bf4e2717a98cf193f947dd6ba1dbdff066c2603"


def validate(report):
    if report["semantic_sha256"] != RESULT or digest(report["evidence"]) != RESULT:
        raise ValueError("Changed historical agreement record")
    return report


def saved():
    wire = FROZEN.read_bytes().replace(b"\r\n", b"\n")
    report = validate(json.loads(REPORT.read_bytes()))
    if comparison(wire, report["decisions"], report["history"], live=False) != report["evidence"]:
        raise ValueError("Saved agreement decisions changed")
    return report


def measure():
    prior, history, wire = capture()
    return prior, validate(grade(wire, history))


def display(report):
    evidence = report["evidence"]
    table = report["history"]["evidence"]["comparison"]
    print("\nHistorical experiments    Language 1250     Formal correct")
    for key in table["roster"]:
        row = table["totals"][key]
        print(f'{key:24} {mid.endpoints.runner.tally(row["language"])}     {row["formal"]["correct"]}')
    print("Open output controls, no new evidence or independent votes")
    for key, record in evidence["controls"].items():
        row = record["totals"]
        print(f'{key:24} {mid.endpoints.runner.tally(row["language"])}     {row["formal"]["correct"]}')
    print("The six-way union uses labels. It cannot choose an answer.")
