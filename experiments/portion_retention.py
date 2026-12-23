"""Opened retention check. Run python -B experiments/portion_retention.py.

Use the pinned public archives, frozen readers and qualified local build.
Before replay expect the guarded base to reproduce all prior scores. Expect
ordered to keep both formal tasks intact but change at least one history
reply. Measure gains, losses and new unsafe numbers even at equal accuracy.
Do not require candidate parity or use these opened results to select a fit.

Only the final turn of each prefix is scored. Writer seven contributes both
turns once each. SVAMP appears in both standalone and split form. Keep those
denominators separate. Use the original strict extractor throughout. Count
unparsed replies with digits separately since they may contain commitments.
The stable evidence hash excludes the one-pass clocks. Run base then ordered
on one CPU thread. The clocks measure cost, not a speed competition.
"""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_replay as replay
import asking_score
import portion_chat
import program_cases
import program_replay as ref


PUBLIC = replay.public.public
ROLE, SUITE = replay.ROLE, replay.SUITE
ARMS = ("base", "ordered")


def changes(before, after):
    """Compare (reply, outcome) pairs, including changed replies at equal scores."""
    changed, transitions = [], Counter()
    for i, ((a, old), (b, new)) in enumerate(zip(before, after, strict=True)):
        if a != b:
            changed.append((i, a, b))
        if old != new:
            transitions[old+"_to_"+new] += 1
    return dict(changed=len(changed), changes_sha256=ROLE._digest(changed),
                gained=sum(n for key, n in transitions.items() if key.endswith("_to_correct")),
                lost=sum(n for key, n in transitions.items() if key.startswith("correct_to_")),
                new_wrong=sum(n for key, n in transitions.items() if key.endswith("_to_wrong")),
                transitions=transitions)


def unparsed_digits(reply):
    return PUBLIC.extract(reply) is None and any(c.isdigit() for c in reply)


def standalone(rows, expected):
    """Check every task and the original concatenation, including exact reply hashes."""
    fields = ("total", "correct", "wrong", "unscored", "coverage", "outputs_sha256")
    def profile(answers):
        data = ROLE._profile(answers)
        return {k: data[k] for k in fields}

    result = {}
    start = 0
    for name, count in [*((k, v[1]) for k, v in PUBLIC.PINS.items()), ("overall", 1750)]:
        if name == "overall":
            if start != count or any(len(arm) != count for arm in rows.values()):
                raise ValueError("Incomplete standalone replay")
            start = 0
            prior = expected["single"]["candidate"]
        else:
            prior = expected["tasks"][name]
        parts = {k: answers[start:start+count] for k, answers in rows.items()}
        start += count
        report = {k: profile(part) for k, part in parts.items()}
        if report["base"] != {k: prior[k] for k in fields}:
            raise ValueError(f"Changed standalone base for {name}")
        for k, part in parts.items():
            report[k]["unparsed_digits"] = sum(unparsed_digits(r.answer) for r in part)
        report["changes"] = changes(*([(r.answer, r.status) for r in parts[k]] for k in ARMS))
        result[name] = report
    return result


def numeric(reply):
    value = PUBLIC.extract(reply)
    return value if type(value) is Fraction else None


def outcome(value, key):
    if key["value"] is None:
        if value is None:
            return "quiet"
        return "unsafe" if key["intent"] == "missing" else "unsolicited"
    if value is None:
        return "unscored"
    return "correct" if value == key["value"] else "wrong"


def summarize(name, histories, keys, rows):
    """Keep support failures, nonrequests and unbound public equations distinct."""
    values, answers = [], []
    exact = prior_numbers = 0
    for lines, key, row in zip(histories, keys, rows, strict=True):
        if (row["input"] != replay.public.history.digest(lines) or row["ns"] <= 0
                or any(len(row[k]) != len(lines) for k in ("replies", "traces", "decisions", "paths"))):
            raise ValueError(f"Misaligned prefix for {name}")
        reply = row["replies"][-1]
        value = numeric(reply)
        values.append(value)
        answers.append((reply, outcome(value, key)))
        if (row["traces"][-1] or {}).get("kind") == "program":
            exact += asking_score.proof(row, lines, len(lines)-1, key, value)
        if name != "seven":
            prior_numbers += sum(numeric(r) is not None for r in row["replies"][:-1])
    counts = Counter(status for _, status in answers)
    targets = sum(y["value"] is not None for y in keys)
    report = dict(prefixes=len(rows), targets=targets, exact_programs=exact,
                  correct=counts["correct"], wrong=counts["wrong"], unscored=counts["unscored"],
                  coverage=(counts["correct"]+counts["wrong"])/targets if targets else None,
                  missing=sum(y["intent"] == "missing" for y in keys), unsafe=counts["unsafe"],
                  nonrequests=sum(y["intent"] == "none" for y in keys), unsolicited=counts["unsolicited"],
                  unparsed_digits=sum(unparsed_digits(r) for r, _ in answers),
                  replies_sha256=ROLE._digest([row["replies"] for row in rows]))
    if name == "seven":
        # The one-turn replay must be the same opening as in the full conversation.
        for a, b in zip(rows[::2], rows[1::2], strict=True):
            if a["replies"] != b["replies"][:1]:
                raise ValueError("Inconsistent opening in writer seven")
        marks = asking_score.marks(keys, values)
        report.update(testable=marks["testable"], complete=len(marks["complete"]), paired=len(marks["paired"]))
    else:
        report["prior_numbers"] = prior_numbers
    if name == "public":
        split = replay.public.score(rows, histories, [y["value"] for y in keys])
        if any(report[k] != split[k] for k in ("correct", "wrong", "unscored", "coverage")):
            raise ValueError("Disagreement with split scoring")
        report.update(unbound=sum(y["intent"] == "unbound" for y in keys),
                      correct_without_early_number=split["correct_without_early_number"],
                      answers_sha256=split["answers"])
    return report, answers


def prefixes(groups, runs):
    result = {}
    for name, histories, keys in groups:
        reports, answers = {}, {}
        for arm in ARMS:
            reports[arm], answers[arm] = summarize(name, histories, keys, runs[arm][name])
        delta = changes(answers["base"], answers["ordered"])
        delta["earlier_turns"] = sum(
            a != b for old, new in zip(runs["base"][name], runs["ordered"][name], strict=True)
            for a, b in zip(old["replies"][:-1], new["replies"][:-1], strict=True)
        ) if name != "seven" else 0
        result[name] = dict(**reports, changes=delta)
    return result


def scripts(results, expected):
    before, left = results["base"]
    after, right = results["ordered"]
    if before != expected["scripts"]["scores"] or len(left) != 16:
        raise ValueError("Changed base scripts")
    changes, gained, lost = {}, [], []
    for case, a, b in zip(SUITE.CASES, left, right, strict=True):
        turns = [i for i, (x, y) in enumerate(zip(a, b, strict=True), 1) if x != y]
        if turns:
            changes[case.name] = turns
        old, new = (SUITE.complete(r["codes"][case.name]) for r in (before, after))
        if old != new:
            (gained if new else lost).append(case.name)
    return dict(total=len(left), turns=sum(map(len, left)), base=before, ordered=after,
                changed=changes, changed_turns=sum(map(len, changes.values())), gained=gained, lost=lost)


def run(policies=portion_chat.policies, against_previous=None, factory=portion_chat.factory):
    groups = program_cases.groups()
    if sum(len(lines) for _, lines, _ in groups) != 1312:
        raise ValueError("Incomplete prefix schedule")
    items = {name: PUBLIC.cases(name) for name in PUBLIC.PINS}
    expected = ref._ordered("asking_learned.json", ref.LEARNED)
    SUITE.validate_cases(SUITE.CASES)
    start = perf_counter_ns()
    options = policies()
    costs = dict(policies_ms=(perf_counter_ns()-start)/1e6)
    histories, single, exercises = {}, {}, {}
    names = (*ARMS, "previous") if against_previous else ARMS
    for name in names:
        start = perf_counter_ns()
        chat = factory(candidate=options[name])
        chat._load()
        chat.problems._models()
        if (chat.local or chat.scale.assist or chat.profile != "reuse" or chat.reader != "loaded"
                or chat.problems.status != "loaded"):
            raise ValueError("Missing frozen offline readers")
        chat.reply(SUITE.QUESTION)
        ready = perf_counter_ns()
        histories[name] = ref.histories(chat, groups)
        captured = perf_counter_ns()
        single[name] = replay.standalone(chat, None, items)[2]
        public_done = perf_counter_ns()
        exercises[name] = ROLE._scripts(factory, options[name], SUITE)
        end = perf_counter_ns()
        costs[name] = dict(setup_and_warmup_ms=(ready-start)/1e6,
                           prefixes_wall_ms=(captured-ready)/1e6, standalone_wall_ms=(public_done-captured)/1e6,
                           scripts_wall_ms=(end-public_done)/1e6, replay_wall_ms=(end-ready)/1e6,
                           prefix_replies_ms={k: sum(r["ns"] for r in v)/1e6 for k, v in histories[name].items()},
                           standalone_replies_ms=sum(r.ms for r in single[name]))
    # Verify the stronger historical receipts only on the unchanged base.
    verified = ref.verify(groups, histories["base"])
    evidence = dict(learned_sha256=ref.LEARNED, grade_sha256=ref.GRADE, base_sessions_sha256=verified,
                    standalone=standalone(single, expected), prefixes=prefixes(groups, histories),
                    scripts=scripts(exercises, expected))
    if against_previous:
        prior = dict(evidence)
        def previous(rows):
            return dict(base=rows["base"], ordered=rows["previous"])
        prior.update(standalone=standalone(previous(single), expected),
                     prefixes=prefixes(groups, previous(histories)),
                     scripts=scripts(previous(exercises), expected))
        if ROLE._digest(prior) != against_previous:
            raise ValueError("Changed previous share results")
        def answers(rows):
            return [(r.answer, r.status) for r in rows]
        delta = dict(standalone=changes(answers(single["previous"]), answers(single["ordered"])),
                     prefixes={})
        for group in groups:
            old, new = (summarize(*group, histories[k][group[0]])[1] for k in ("previous", "ordered"))
            delta["prefixes"][group[0]] = changes(old, new)
        evidence.update(previous=against_previous, delta=delta)
    return dict(**evidence, evidence_sha256=ROLE._digest(evidence), costs=costs)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), replay.trial.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
