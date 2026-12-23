"""Public-only replay of four frozen intermediate proposal routes.

The union is a retrospective oracle ceiling. Proposal capture receives only
unlabeled text, and produces no instruction about which proposal to select.
"""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

import contender_replay as endpoints
import system_cases as cases


RESULTS = Path(__file__).resolve().parent / "results"
ASKING = "ea33116ee463801c7265787678c997a39adb3bf9d7f44beec74699129ae38ff5"
TYPED = "b765ff398e4b65bd42d0ea69142162c4ff1246883b9f98fb9cf4ef10ecb3835a"
ARMS = ("scope_quorum", "ordered", "words", "open_quorum")
ROSTER = ("v028", "composed", *ARMS)
# Prior independent replay. These counts are registered before measuring here.
EXPECTED = {"scope_quorum": (847, 358, 545, 89), "ordered": (851, 427, 472, 105),
            "words": (855, 441, 454, 107), "open_quorum": (919, 521, 310, 134)}
EXPECTED_UNION = dict(endpoints=876, all=1037, beyond_endpoints=161,
                      all_four_beyond_endpoints=76, uniquely_v028=9, uniquely_composed=67)


def anchors():
    prior = endpoints.saved()["evidence"]
    sources = {task: pin for task, (_, _, pin) in cases.public.PINS.items()}
    if prior["sources"] != sources:
        raise ValueError("Changed public source schedule")
    old = {task: row["old"] for task, row in prior["comparison"]["tasks"].items()}
    new = {task: row["new"] for task, row in prior["comparison"]["tasks"].items()}
    asking = cases.pinned(RESULTS / "asking_learned.json", ASKING)["methods"]["ordered"]["tasks"]
    typed = cases.pinned(RESULTS / "typed_replay.json", TYPED)["runs"]
    expected = {"ordered": asking}
    for arm in ("scope_quorum", "words", "open_quorum"):
        rows = typed[arm]["report"]["tasks"]
        if {task: row["source"] for task, row in rows.items()} != sources:
            raise ValueError(f"Changed {arm} source schedule")
        expected[arm] = {task: row["candidate"] for task, row in rows.items()}
    for arm, tasks in expected.items():
        if set(tasks) != set(sources) or any(tasks[k]["total"] != n
                                            for k, (_, n, _) in cases.public.PINS.items()):
            raise ValueError(f"Changed {arm} task roster")
    return {"v028": old, "composed": new}, expected


def build(arm):
    import program_replay
    import typed_replay

    if arm == "ordered":
        return program_replay.instance(program_replay.policy())
    if arm not in ARMS:
        raise ValueError("Unknown intermediate route")
    strategy, _ = typed_replay.build(arm)
    chat = typed_replay.typed.factory(strategy)
    chat._load()
    chat.problems._models()
    if chat.profile != "reuse" or chat.reader != "loaded" or chat.problems.status != "loaded":
        raise ValueError("Missing frozen readers")
    chat.reply(program_replay.replay.SUITE.QUESTION)
    return chat


def text_hash(text):
    return sha256(text.encode("utf8")).hexdigest()


def proposal(chat, raw, answer):
    """Preserve an executed voice before the evaluation adapter grades it."""
    value = cases.public.extract(answer)
    trace = getattr(chat.candidate, "trace", None)
    decision = getattr(chat.candidate, "decision", None)
    path = getattr(chat, "path", None)
    if path is not None:
        path = dict(path)
    # The raw source and response are addressed by hashes. Keep executable
    # operand addresses and normalized typed values without embedding the input.
    operation = None if not trace else {k: trace[k] for k in
        ("kind", "op", "slots", "total", "prior", "distance", "roles", "parts", "query", "target", "people")
        if k in trace}
    return dict(input_sha256=text_hash(raw), reply_sha256=text_hash(answer),
                value=None if value is None else str(value),
                value_type="unparsed" if value is None else "boolean" if isinstance(value, str) else "number",
                lineage=dict(path=path, operation=deepcopy(operation), decision=deepcopy(decision),
                             trace_sha256=cases.suite.digest(trace),
                             decision_sha256=cases.suite.digest(decision),
                             basis_sha256=cases.suite.digest(chat.basis)))


def capture(arm, items):
    import asking_replay as replay

    start = perf_counter()
    chat = build(arm)
    ready = perf_counter()
    turn = replay.SUITE.turn
    stream = []

    def record(instance, raw):
        # Only raw is sent to Chat. ROLE._reply computes grade after this
        # function returns; neither gold nor task name enters this capture.
        answer, elapsed = turn(instance, raw)
        stream.append(proposal(instance, raw, answer))
        return answer, elapsed

    with patch.object(replay.SUITE, "turn", record):
        _, profiles, rows = replay.standalone(chat, None, items)
    proposals, codes = {}, {}
    offset = 0
    for task, dataset in items.items():
        end = offset + len(dataset)
        local = stream[offset:end]
        seen = rows[offset:end]
        for (raw, _), reply, p in zip(dataset, seen, local, strict=True):
            if p["input_sha256"] != text_hash(raw) or p["reply_sha256"] != text_hash(reply.answer):
                raise ValueError("Misaligned proposal capture")
        proposals[task] = local
        codes[task] = "".join(reply.status[0] for reply in seen)
        offset = end
    if offset != len(stream) or offset != len(rows):
        raise ValueError("Missing proposal rows")
    return proposals, profiles, codes, dict(setup_seconds=ready-start, replay_seconds=perf_counter()-ready)


def verify(arm, profiles, codes, expected):
    counts = cases.totals(codes)
    if set(profiles) != set(expected) or set(profiles) != set(codes):
        raise ValueError(f"Unmatched {arm} task roster")
    anchors = {}
    for task, row in profiles.items():
        for key in ("total", "correct", "wrong", "unscored", "missing", "fallbacks", "outputs_sha256"):
            if row[key] != expected[task][key]:
                raise ValueError(f"Changed {arm} {task}: {key}")
        if any(row[k] != counts[task][k] for k in ("total", "correct", "wrong", "unscored")):
            raise ValueError(f"Inconsistent {arm} {task} grades")
        anchors[task] = row["outputs_sha256"]
    return anchors


def analyze(codes):
    if set(codes) != set(ROSTER):
        raise ValueError("Missing contender")
    totals = {name: cases.totals(codes[name]) for name in ROSTER}
    per_task, aggregate = {}, Counter()
    arm_novel = Counter()
    for task in cases.public.PINS:
        masks = []
        summaries = Counter()
        novel = Counter()
        for marks in zip(*(codes[name][task] for name in ROSTER), strict=True):
            mask = sum((1 << i) for i, mark in enumerate(marks) if mark == "c")
            masks.append(mask)
            summaries["endpoints"] += bool(mask & 3)
            summaries["all"] += bool(mask)
            summaries["beyond_endpoints"] += bool(mask and not mask & 3)
            summaries["all_four_beyond_endpoints"] += mask == 60
            summaries["uniquely_v028"] += mask == 1
            summaries["uniquely_composed"] += mask == 2
            if not mask & 3:
                for i, name in enumerate(ARMS, 2):
                    novel[name] += bool(mask & (1 << i))
        transitions = {}
        for name in ARMS:
            transitions[name] = {}
            for base in ROSTER[:2]:
                a, b = codes[base][task], codes[name][task]
                transitions[name][base] = dict(
                    **cases.transitions(a, b),
                    gained=sum(x != "c" and y == "c" for x, y in zip(a, b, strict=True)),
                    lost=sum(x == "c" and y != "c" for x, y in zip(a, b, strict=True)))
        per_task[task] = dict(codes={name: codes[name][task] for name in ROSTER},
                              correct_mask=masks, oracle=dict(summaries),
                              beyond_endpoints=dict(novel), transitions=transitions)
        aggregate.update(summaries)
        arm_novel.update(novel)
    return dict(roster=list(ROSTER), totals=totals, tasks=per_task, oracle=dict(aggregate),
                beyond_endpoints=dict(arm_novel))


def measure():
    import torch

    codes, expected = anchors()
    items = {task: cases.public.cases(task) for task in cases.public.PINS}
    default = cases.pinned(RESULTS / "public_default.json", endpoints.HISTORICAL_LEDGERS["public_default"])
    if cases.public.files("default") != default["checkpoints"]:
        raise ValueError("Changed ordinary reader checkpoints")
    streams, reproduction, costs = {}, {}, {}
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        with (torch.inference_mode(), redirect_stdout(sys.stderr),
              patch("socket.socket.connect", side_effect=AssertionError("Network")),
              patch("socket.socket.connect_ex", side_effect=AssertionError("Network")),
              patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
            for arm in ARMS:
                stream, profiles, codes[arm], costs[arm] = capture(arm, items)
                streams[arm] = stream
                reproduction[arm] = verify(arm, profiles, codes[arm], expected[arm])
    finally:
        torch.set_num_threads(threads)
    result = analyze(codes)
    for arm, expected_counts in EXPECTED.items():
        row = result["totals"][arm]["all"]
        if (*[row[k] for k in ("correct", "wrong", "unscored")],
                result["beyond_endpoints"][arm]) != expected_counts:
            raise ValueError(f"Changed retrospective counts for {arm}")
    if result["oracle"] != EXPECTED_UNION or any(r["formal"]["correct"] != 500 for r in result["totals"].values()):
        raise ValueError("Changed oracle or formal protections")
    evidence = dict(schema=1, source_anchors={"prior_contender": endpoints.COMPARISON,
                                              "asking_learned": ASKING, "typed_replay": TYPED},
                    sources={task: pin for task, (_, _, pin) in cases.public.PINS.items()},
                    reproduced_outputs=reproduction, comparison=result,
                    proposal_sha256={arm: cases.suite.digest(stream) for arm, stream in streams.items()})
    # Stream values are intentionally separate from published aggregate grades;
    # they contain no correctness/eligibility metadata.
    return dict(evidence=evidence, semantic_sha256=cases.suite.digest(evidence), proposals=streams,
                eligibility={arm: "withheld_unsafe" if arm == "open_quorum" else "research_only" for arm in ARMS},
                costs=costs)
