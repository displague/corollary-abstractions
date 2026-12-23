"""Replay the v0.28 operating point against the v0.29 composed experiment.

Public, already-opened questions only. The fallback is an arithmetic control on
archived grades, not a conversation policy or evidence of safe arbitration.
"""
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import system_cases as cases
import system_evaluation as runner


RESULTS = Path(__file__).resolve().parent / "results"
HISTORICAL_SOURCE = "9884a2d4c561f83a09023c61160613a9b3a9cb4e"
HISTORICAL_REPORT = "af994d0d21bc944ce95f318a8700f15ebe200e0b8aa28ef6d1df8dcbcd046f81"
ASSEMBLED_SEMANTIC = "299e454f655ec539739199fa46e815590211c8b0a2fb11ca0c6a26fd63a5262e"
HISTORICAL_MODULES = {
    "requested_trial.py": "27c6507fd0b163ff6a746edd12936465a1cd20e586efc484ec143a5b4047af0f",
    "role_chat.py": "cff74f6d727cec5b8a87a977617cb25c0659d6c7807825e9ae2479e92c96b5d8",
    "train_requested.py": "fd769d99b76f40bfcce1f195965e6d8408c93d02abbf81f8915f99076be04076",
    "requested_program.py": "9ec21dacf36c1170f911612bf04d79553334c50cf5307a14985ca7e2773cbb07",
    "public_chat.py": "76eae8b9fa08c8eafaa0ec3a6cccb6df3164d11bf8d5429e0980d5af834fe01d",
    "inventory_reader.py": "8d5b55b7a68611f8dd1903a02147389640f03f1ffc088a8dbe8ab6ec0aa2fdab",
    "train_transfer_roles.py": "00a03df94326c62b2e1a328b9e4a73116b361932e0a1b90d175ce85adb8c939c",
}
HISTORICAL_LEDGERS = {
    "public_default": "259356e63235c5f36c0992a0fcd99984884eb249c9ba9de0473ee86a077c6555",
    "inventory_trial": "1934f018e8788830e5693a4d9f5a4c98ea34f35e6185e9acc69b11f71f7c659a",
    "transfer_roles": "5ac2549d69e8b12d2d3c4f6f934a6e6471a956ccdaabd7d70f9179c9eb724ad5",
    "requested_programs": "153f5e73d0b64b50ab645b7761efcf50bc35563565d3d6f669a4713b67bb9e8d",
}
# Registered from an independent prior replay, before this evaluator was run.
EXPECTED_PAIRS = {"cc": 670, "cw": 16, "cu": 32, "wc": 27, "ww": 59,
                  "wu": 44, "uc": 131, "uw": 309, "uu": 462}


def anchors():
    for name, pin in HISTORICAL_MODULES.items():
        text = (RESULTS.parent / name).read_text(encoding="utf8")
        if sha256(text.encode()).hexdigest() != pin:
            raise ValueError(f"Changed historical module {name}")
    for name, pin in HISTORICAL_LEDGERS.items():
        cases.pinned(RESULTS / (name + ".json"), pin)
    old = cases.pinned(RESULTS / "requested_chat.json", HISTORICAL_REPORT)
    new = json.loads((RESULTS / "assembled_assignments.json").read_bytes())
    evidence = new["evidence"]
    if (new["semantic_sha256"] != ASSEMBLED_SEMANTIC
            or cases.suite.digest(evidence) != ASSEMBLED_SEMANTIC
            or evidence["schedule"] != runner.SCHEDULE):
        raise ValueError("Changed assembled evidence")
    if set(old["tasks"]) != set(cases.public.PINS):
        raise ValueError("Changed historical public task roster")
    for task, (_, count, pin) in cases.public.PINS.items():
        item = old["tasks"][task]
        if item["source"] != pin or item["total"] != count:
            raise ValueError(f"Changed source schedule for {task}")
    return old, evidence["results"]["composed"]


def historical_replay():
    import torch
    import requested_trial

    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        with (torch.inference_mode(), redirect_stdout(sys.stderr),
              patch("socket.socket.connect", side_effect=AssertionError("Network")),
              patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
            models, _, _ = requested_trial.training.load()
            return requested_trial.role_chat.measure(
                True, factory=lambda: requested_trial.Candidate(models))
    finally:
        torch.set_num_threads(threads)


def historical_codes(actual, expected):
    # The historical public output hash includes both reply text and grade. The
    # ledger predates per-turn state hashes; preserve its reset and script checks.
    for key in ("candidate", "backend", "warmup_correct", "retention", "scripts",
                "incorrect_events", "lists"):
        if cases.suite.digest(actual[key]) != cases.suite.digest(expected[key]):
            raise ValueError(f"Changed historical control: {key}")
    def observations(record):
        return {key: [{k: v for k, v in row.items() if k != "ms"} for row in rows]
                for key, rows in record["turns"].items()}

    if cases.suite.digest(observations(actual)) != cases.suite.digest(observations(expected)):
        raise ValueError("Changed historical conversation observations")
    if set(actual["tasks"]) != set(expected["tasks"]):
        raise ValueError("Changed historical replay tasks")
    codes = {}
    for task, recorded in expected["tasks"].items():
        observed = actual["tasks"][task]
        for key in ("source", "total", "correct", "wrong", "unscored", "outcomes",
                    "outputs_sha256", "provisional_events", "lost"):
            if observed[key] != recorded[key]:
                raise ValueError(f"Changed historical {task}: {key}")
        codes[task] = observed["outcomes"]
    counts = cases.totals(codes)["all"]
    if any(actual["overall"][k] != counts[k] for k in ("total", "correct", "wrong", "unscored")):
        raise ValueError("Historical totals disagree with grades")
    return codes


def composed_codes(datasets, replies, states, expected, reference_codes):
    if set(datasets) != set(replies) or set(datasets) != set(states):
        raise ValueError("Unmatched public schedules")
    codes = {}
    for task, pairs in datasets.items():
        if any(len(row) != 1 for row in replies[task] + states[task]):
            raise ValueError(f"Changed public turn count for {task}")
        if cases.suite.digest(replies[task]) != expected["reply_hashes"][task]:
            raise ValueError(f"Changed composed replies for {task}")
        if cases.suite.digest(states[task]) != expected["state_hashes"][task]:
            raise ValueError(f"Changed composed state for {task}")
        outcomes = "".join(cases.grade(row[0], gold)
                           for row, (_, gold) in zip(replies[task], pairs, strict=True))
        if cases.transitions(reference_codes[task], outcomes) != expected["versus_qwen"][task]:
            raise ValueError(f"Changed composed grade positions for {task}")
        codes[task] = outcomes
    if cases.totals(codes) != expected["public"]:
        raise ValueError("Changed composed public totals")
    return codes


def covered(tasks, old, new):
    """Two retrospective controls. Neither chooses deployable answers."""
    common, quota, included = Counter(), 0, [0, 0]
    errors, expected = [0, 0], [Fraction(), Fraction()]
    for key in tasks:
        a, b = old[key], new[key]
        common.update(x+y for x, y in zip(a, b, strict=True) if "u" not in (x, y))
        size = min(len(c)-c.count("u") for c in (a, b))
        quota += size
        for side, codes in enumerate((a, b)):
            scored = len(codes)-codes.count("u")
            included[side] += scored
            errors[side] += codes.count("w")
            if scored:
                expected[side] += Fraction(size * codes.count("w"), scored)
    return dict(common=dict(scored=sum(common.values()), old_wrong=common["wc"]+common["ww"],
                            new_wrong=common["cw"]+common["ww"]),
                uniform=dict(scored=quota, old_expected_wrong=str(expected[0]),
                             new_expected_wrong=str(expected[1])),
                original_error=[str(Fraction(w, n)) if n else None
                                for w, n in zip(errors, included, strict=True)])


def compare(old_codes, new_codes):
    old = cases.totals(old_codes)
    new = cases.totals(new_codes)
    fallback_codes = {}
    tasks = {}
    pooled = Counter()
    for task in cases.public.PINS:
        first, second = old_codes[task], new_codes[task]
        pairs = Counter(a + b for a, b in zip(first, second, strict=True))
        pooled.update(pairs)
        # Substitute the old grade exactly where the new answer is unscored.
        # This does not alter, inspect or rescore either candidate's answers.
        fallback = "".join(a if b == "u" else b for a, b in zip(first, second, strict=True))
        fallback_codes[task] = fallback
        tasks[task] = dict(old=first, new=second, fallback=fallback,
                           paired=dict(sorted(pairs.items())),
                           transitions=cases.transitions(first, second),
                           lost=pairs["cw"] + pairs["cu"],
                           gained=pairs["wc"] + pairs["uc"])
    return dict(tasks=tasks, paired=dict(sorted(pooled.items())), old=old, new=new,
                language_coverage=covered(cases.LANGUAGE, old_codes, new_codes),
                per_task_coverage={k: covered([k], old_codes, new_codes) for k in tasks},
                fallback_arithmetic_control=cases.totals(fallback_codes))


COMPARISON = "381b8191ab5e86dea3b7846df8de8431917ee0e0561d13f6a40da1d146240acb"


def saved():
    result = json.loads((RESULTS / "prior_contender.json").read_bytes())
    old, _ = anchors()
    evidence = result["evidence"]
    if result["semantic_sha256"] != COMPARISON or cases.suite.digest(evidence) != COMPARISON:
        raise ValueError("Changed paired replay")
    earlier = {k: v["outcomes"] for k, v in old["tasks"].items()}
    current = {k: row["new"] for k, row in evidence["comparison"]["tasks"].items()}
    if compare(earlier, current) != evidence["comparison"]:
        raise ValueError("Inconsistent paired replay")
    return result


def measure():
    old_anchor, new_anchor = anchors()
    datasets = {task: cases.public.cases(task) for task in cases.public.PINS}
    public_groups = {task: [(question,) for question, _ in rows]
                     for task, rows in datasets.items()}
    reference, reference_codes = cases.reference()
    old = historical_replay()
    old_codes = historical_codes(old, old_anchor)
    replies, states, costs = runner.capture("composed", public_groups, False)
    new_codes = composed_codes(datasets, replies, states, new_anchor, reference_codes)
    comparison = compare(old_codes, new_codes)
    if comparison["paired"] != EXPECTED_PAIRS:
        raise ValueError("Changed historical-to-composed paired grades")
    if any(comparison[side]["formal"]["correct"] != 500 for side in ("old", "new")):
        raise ValueError("Changed formal protections")
    evidence = dict(schema=1, historical_source=HISTORICAL_SOURCE,
                    historical_report=HISTORICAL_REPORT, historical_ledgers=HISTORICAL_LEDGERS,
                    historical_modules=HISTORICAL_MODULES,
                    composed_report=ASSEMBLED_SEMANTIC, reference=reference["archive"],
                    sources={task: pin for task, (_, _, pin) in cases.public.PINS.items()},
                    historical_outputs={task: row["outputs_sha256"]
                                        for task, row in old["tasks"].items()},
                    composed_replies={task: new_anchor["reply_hashes"][task] for task in datasets},
                    composed_states={task: new_anchor["state_hashes"][task] for task in datasets},
                    comparison=comparison)
    if cases.suite.digest(evidence) != COMPARISON:
        raise ValueError("Changed contender snapshot")
    return dict(evidence=evidence, semantic_sha256=cases.suite.digest(evidence),
                costs=dict(historical_setup_seconds=old["setup_seconds"],
                           historical_reply_timings={task: row["all_replies"]
                                                     for task, row in old["tasks"].items()},
                           composed=costs))
