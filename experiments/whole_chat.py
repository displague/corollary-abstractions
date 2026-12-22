"""ADR 0083. Compare actual chat profiles and stage a reviewed selection outside runtime."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
import re
from statistics import median
import sys
from time import perf_counter_ns
from unittest.mock import patch

import chat_profiles as profiles
from whole_chat_cases import CASES

NAMES = ("standard", "reuse", "participants")
TREATMENTS = NAMES[1:]
ROUNDS = 3
REPEATS = 7
QUESTION = "I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?"
HERE = Path(__file__).resolve().parent
# Union of modules loaded during the pilot across all three profiles.
# A new import requires reviewing the scope of the next comparison.
SOURCES = set("""
expression_engine expression_parity formal_expression operation_program
chat_identity chat_library chat_profiles claim_reader claims concept_reader concepts dialogue
entity_state external_rates lesson_reader local_dialogue local_imagination local_quantities
natural_chat natural_language natural_model natural_rules object_reader object_roles object_veto
owned owner_reader participant_lexicon participant_native participant_reader public_chat quantity_chat quantity_links
quantity_literals quantity_memory quantity_native quantity_reader rate_scenario reader_registry reference_chat
relation_reader relation_types relations report_vocabulary scale_chat scale_laws scale_reader
scope_reader source_chat whole_chat whole_chat_cases word_problem_coverage word_problem_pairs
""".split())


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def validate_cases(cases):
    if len({c.name for c in cases}) != len(cases) or not any(c.protected for c in cases):
        raise ValueError("Missing protections or duplicate cases")
    for c in cases:
        if (not c.name or not c.group or not any(c.expected)
                or len(c.turns) != len(c.expected)
                or (c.forbidden and len(c.forbidden) != len(c.turns))):
            raise ValueError("Incomplete script")


def score(case, answers):
    exclusions = case.forbidden or (None,)*len(case.turns)
    codes = []
    for reply, expected, forbidden in zip(answers, case.expected, exclusions, strict=True):
        if forbidden and forbidden in reply:
            codes.append("!")
        elif expected is None:
            codes.append("-")
        else:
            codes.append("+" if expected in reply else "x")
    return "".join(codes)


def complete(codes):
    return "x" not in codes and "!" not in codes


def fresh(name):
    from dialogue import Chat
    if name == "participants":
        return Chat(participants=True)
    return Chat(profile=name)


def capacities(chat):
    if not chat.concepts or not chat.concepts.instances:
        return []
    return sorted((str(k), str(v)) for k, v in chat.concepts.instances.facts.items())


def cleared(chat):
    p = chat.problems
    return not (chat.recent or chat._memory() or chat.basis or chat.scenario or chat.comparison
                or chat.scale.last or chat.scale.steps or chat.scale.partial or chat.scale.pending
                or chat.scale.options or chat.scale.awaiting_withdrawal or chat.scale.carry_proposal
                or chat.trip_factor or p.problem or p.share or p.source or p.output
                or capacities(chat) or (chat.concepts and chat.concepts.records))


def turn(chat, question):
    start = perf_counter_ns()
    answer = chat.reply(question)
    return answer, perf_counter_ns()-start


def exercise(name, factory=fresh):
    codes, changes, resets, trace, durations = {}, [], [], [], {}
    for case in CASES:
        chat = factory(name)
        answers = []
        durations[case.name] = 0
        for i, question in enumerate(case.turns):
            before = capacities(chat)
            answer, elapsed = turn(chat, question)
            durations[case.name] += elapsed
            answers.append(answer)
            after = capacities(chat)
            if case.group == "reports" and i == 1 and before != after:
                changes.append(case.name)
            if question in ("Start over.", "reset") and not cleared(chat):
                resets.append(case.name)
            trace.append((answer, chat._memory(), after))
        codes[case.name] = score(case, answers)

    chat = factory(name)
    chat.reply("local on")
    enabled = chat.local
    chat.reply("local off")
    toggle = enabled and not chat.local
    chat = factory(name)
    initial = chat.reply(QUESTION)
    trace.append(initial)
    if initial != "I get 16 eggs from 64 × 3 ÷ 12.":
        resets.append("cookies")
    repeats = []
    for _ in range(REPEATS):
        reset, t1 = turn(chat, "reset")
        clean = cleared(chat)
        answer, t2 = turn(chat, QUESTION)
        basis, t3 = turn(chat, "Why?")
        trace.append((reset, answer, basis))
        if (not clean or answer != "I get 16 eggs from 64 × 3 ÷ 12."
                or "64 × 3 ÷ 12 = 16 eggs." not in basis):
            resets.append("cookies")
        repeats.append(t1 + t2 + t3)
    return dict(codes=codes, changed_capacity=changes, reset_failures=resets,
                local_toggle=toggle, trace=digest(trace), script_ns=durations, repeat_ns=repeats)


def summarize(rounds):
    if len(rounds) != ROUNDS:
        raise ValueError("Incomplete repetitions")
    first = rounds[0]
    expected = {case.name for case in CASES}
    for row in rounds:
        if set(row["codes"]) != expected or set(row["script_ns"]) != expected:
            raise ValueError("Unpaired scripts")
        if (not isinstance(row["trace"], str) or not re.fullmatch("[a-f0-9]{64}", row["trace"])
                or type(row["local_toggle"]) is not bool
                or any(not isinstance(row[k], list) or set(row[k]) - (expected | {"cookies"})
                       for k in ("changed_capacity", "reset_failures"))):
            raise ValueError("Invalid trace or state checks")
        for case in CASES:
            codes = row["codes"][case.name]
            if not isinstance(codes, str) or len(codes) != len(case.turns) or any(
                    c not in ("-!" if e is None else "+x!")
                    for c, e in zip(codes, case.expected, strict=True)):
                raise ValueError("Invalid turn outcomes")
        if len(row["repeat_ns"]) != REPEATS or any(
                type(t) is not int or t <= 0 for t in (*row["repeat_ns"], *row["script_ns"].values())):
            raise ValueError("Invalid timings")
        for k in ("codes", "changed_capacity", "reset_failures", "local_toggle", "trace"):
            if row[k] != first[k]:
                raise ValueError("Unstable outcomes")
    times = sorted(t for row in rounds for t in row["script_ns"].values())
    codes = first["codes"]
    count = sum(map(complete, codes.values()))
    return dict(complete=count, correct=sum(s.count("+") for s in codes.values()),
                prohibited=sum(s.count("!") for s in codes.values()),
                protected_failed=[c.name for c in CASES if c.protected and not complete(codes[c.name])],
                total_ns=sum(times), p95_ms=times[ceil(.95*len(times))-1]/1e6,
                ms_per_success=sum(times)/1e6/ROUNDS/count if count else None,
                repeat_median_ms=[median(row["repeat_ns"])/1e6 for row in rounds])


def compare(old, new):
    a, b = summarize(old["rounds"]), summarize(new["rounds"])
    prior, candidate = old["rounds"][0], new["rounds"][0]
    lost = []
    for name, codes in sorted(prior["codes"].items()):
        after = candidate["codes"][name]
        for i, (x, y) in enumerate(zip(codes, after, strict=True), start=1):
            if (x == "+" and y != "+") or (x != "!" and y == "!"):
                lost.append(f"{name}/{i}")
    reasons = []
    if lost:
        reasons.append("lost or newly prohibited turns")
    if b["protected_failed"]:
        reasons.append("protected scripts")
    if candidate["changed_capacity"] or candidate["reset_failures"]:
        reasons.append("capacity or reset checks")
    if not candidate["local_toggle"]:
        reasons.append("lost local toggle")
    if b["p95_ms"] > 200 or b["total_ns"] > a["total_ns"]*1.25:
        reasons.append("dialogue time budget")
    if new["bytes"] > old["bytes"] + 2*1024**2:
        reasons.append("checkpoint budget")
    if new["checkpoints"] != old["checkpoints"]:
        if b["complete"] <= a["complete"]:
            reasons.append("no completion gain")
        reasons.append("changed reader needs separate approval and fresh public evidence")
    else:
        if new["bytes"] > old["bytes"] or prior["trace"] != candidate["trace"]:
            reasons.append("efficiency comparison changed size or behavior")
        if any(y > .90*x for x, y in zip(a["repeat_median_ms"], b["repeat_median_ms"], strict=True)):
            reasons.append("reset speedup below 10%")
    return dict(accepted=not reasons, reasons=reasons, lost_turns=lost)


def inventory(name):
    from public_chat import files, WEIGHTS
    hashes = files("participants" if name == "participants" else "default")
    return dict(checkpoints=hashes, bytes=sum((WEIGHTS/k).stat().st_size for k in hashes if k.endswith(".pt")))


def source_id():
    # Treat equivalent Windows and Unix checkouts alike.
    return {k+".py": sha256((HERE/(k+".py")).read_text(encoding="utf-8").encode()).hexdigest()
            for k in sorted(SOURCES)}


def measure():
    import torch
    import chat_library

    validate_cases(CASES)
    sources = source_id()
    torch.set_num_threads(1)
    evidence = {name: dict(**inventory(name), rounds=[]) for name in NAMES}
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        for name in NAMES:
            warm = fresh(name)
            warm.reply(QUESTION)
            if warm.problems.status != "loaded":
                raise ValueError(f"Unavailable quantity weights in {name}")
        entries = digest(chat_library._library()[0])
        for r in range(ROUNDS):
            for name in NAMES[r:] + NAMES[:r]:
                evidence[name]["rounds"].append(exercise(name))
    for name, result in evidence.items():
        if inventory(name)["checkpoints"] != result["checkpoints"]:
            raise ValueError("Changed checkpoints")
        result["summary"] = summarize(result["rounds"])
        print(name, result["summary"])
    decisions = {name: compare(evidence["standard"], evidence[name]) for name in TREATMENTS}
    loaded = {Path(m.__file__).resolve() for m in tuple(sys.modules.values())
              if getattr(m, "__file__", None) and str(m.__file__).endswith(".py")}
    extra = {f.stem for f in loaded if f.parent == HERE} - SOURCES
    if extra or source_id() != sources:
        raise ValueError(f"Changed or unrecorded source modules: {extra}")
    print(decisions)
    return dict(schema=1, python=platform.python_version(), torch=str(torch.__version__),
                sources=sources, library=entries, profiles=evidence, decisions=decisions)


def stage(report, destination):
    """No runtime writes. Only this experiment's unchanged-weights challenger is eligible."""
    import chat_library
    import torch
    raw = report.read_bytes().replace(b"\r\n", b"\n")
    data = json.loads(raw)
    if (type(data["schema"]) is not int or data["schema"] != 1
            or data["python"] != platform.python_version() or data["torch"] != str(torch.__version__)
            or data["library"] != digest(chat_library._library()[0])):
        raise ValueError("Incompatible report")
    if data["sources"] != source_id():
        raise ValueError("Missing or changed runtime sources")
    old, new = (data["profiles"][k] for k in ("standard", "reuse"))
    for name, row in (("standard", old), ("reuse", new)):
        assets = inventory(name)
        if any(row[k] != v for k, v in assets.items()) or summarize(row["rounds"]) != row["summary"]:
            raise ValueError("Changed assets or results")
    decision = compare(old, new)
    if not decision["accepted"] or decision != data["decisions"]["reuse"]:
        raise ValueError("Rejected comparison")
    write(destination, dict(schema=1, profile="reuse", previous="standard",
                            evidence=sha256(raw).hexdigest()))


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", type=Path, metavar="NEW_REPORT")
    action.add_argument("--stage", type=Path, metavar="NEW_SELECTION")
    action.add_argument("--rollback", type=Path, metavar="NEW_SELECTION")
    parser.add_argument("--report", type=Path, default=profiles.REPORT)
    parser.add_argument("--selection", type=Path, default=profiles.SELECTION)
    args = parser.parse_args()
    if args.measure:
        write(args.measure, measure())
    elif args.stage:
        if profiles.selection(json.loads(args.selection.read_bytes()), args.report) != "standard":
            raise ValueError("Stale incumbent")
        stage(args.report, args.stage)
    else:
        if profiles.selection(json.loads(args.selection.read_bytes()), args.report) != "reuse":
            raise ValueError("No predecessor")
        write(args.rollback, profiles.BASELINE)


if __name__ == "__main__":
    main()
