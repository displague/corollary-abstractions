"""Matched histories with one changed commitment. See ENDORSEMENT.md."""

import argparse
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns

from experiments.owner_choice import plain, report
from experiments.owner_choice.records import digest
from . import binding_trial as study, crossed, scope_eval
from .support_repeat import SOURCE

HISTORY = "2aa774e0245ba034f7293db22096ae773e71e8d277847329a8a71bd8460798fd"
KEYS = "7349ac59c2788cabceb9f6ed079ea315b62c05034b97250a6d7920e6f4be9da0"
PINS = {"endorsement": (HISTORY, KEYS),
        "balanced": ("d6ff2db0d37c915120552e128ca15dab87fa15310c2d254e91d032d8761cdfa2",
                     "9e48139b39b022300006169b867f609ae3ab2aef9be76a59d46c6f6afc9bf6eb")}
# Preserve the original two-population timing and replay roster.
COHORTS = {
    **PINS,
    "detour": ("5cfe916e59233f69cf45b0c26a2e01221e432fb022f6bc6b1e6bd17e8294f7b5",
               "09e3f58acf969460c9e8687778c0d0a5ce9c30d4cfd8d1c9bdf1d41fbe70486f"),
    "assent": ("69d84c7983d56337027e0839b1d10c15b530d17021afa54675946db918641a6a",
               "9d87eba32b72fb7f124f9ec3655844aa27aa1ffc370db17b7dcbfc601238534c"),
}
PROMPT = ("Use only quantities the user asserts directly as facts. Disregard a denial, "
          "a hypothetical or uncertain quantity, and another person's claim unless endorsed. "
          + study.INSTRUCTION)


def histories(story):
    first = story["lines"]
    i = story["index"]
    if type(i) is not int or not 0 <= i < len(first):
        raise ValueError("Bad changed position")
    second = first.copy()
    second[i] = story["alternate"]
    before, after = (re.findall(r"\d+", h[i]) for h in (first, second))
    if before != after or len(before) != 1 or first == second:
        raise ValueError("Unmatched quantity")
    return first, second


def direct_side(story, key):
    a, b = key["a"], key["b"]
    if (key["id"] != story["id"] or a[0] != b[0] or type(key["first_person"]) is not bool
            or any(type(i) is not int for i in (*a[2], *b[2]))):
        raise ValueError("Unmatched question")
    small, large = sorted((a, b), key=lambda r: len(r[2]))
    if (len(large[2]) != len(small[2]) + 1 or story["index"] in small[2]
            or set(large[2]) != set(small[2]) | {story["index"]}
            or not ((small[1] == "missing" and type(large[1]) is int)
                    or (type(small[1]) is int and large[1] == "conflict"))):
        raise ValueError("Mismatched evidence")
    return int(large is b)


def stories(cohort):
    return crossed.read(cohort+"_blind.json", COHORTS[cohort][0])


def keys(cohort):
    return crossed.read(cohort+"_keys.json", COHORTS[cohort][1])


def check(cohort):
    totals = dict(pairs=0, same=0, shorter=0, ties=0, at_most_eight=0)
    for story, key in zip(stories(cohort), keys(cohort), strict=True):
        changed = story["index"]
        side = direct_side(story, key)
        first, second = histories(story)
        for label, lines in zip(("a", "b"), (first, second), strict=True):
            answer = key[label]
            study.item(dict(value=None, setup_hits=0), answer, lines, True)
            if answer[1] == "conflict":
                nums = [re.findall(r"\d+", lines[i]) for i in answer[2]]
                if any(len(x) != 1 for x in nums) or nums[0] == nums[1]:
                    raise ValueError("No actual conflict")
        lengths = [len(h[changed].split()) for h in (first, second)]
        totals["pairs"] += 1
        totals["shorter"] += lengths[side] < lengths[1-side]
        totals["ties"] += lengths[side] == lengths[1-side]
        totals["at_most_eight"] += lengths[side] <= 8 < lengths[1-side]
        totals["same"] += key["a"][1] == key["b"][1]
    return totals


def classify(predict, cohort):
    # Single sentences, no joint access even to the other wording.
    rows = stories(cohort)
    outputs = [[predict(h[row["index"]]) for h in histories(row)] for row in rows]
    def counts(cases):
        return dict(pairs=sum(a is True and b is False for a, b in cases),
                    rejected=sum(a is False for a, _ in cases),
                    accepted=sum(b is True for _, b in cases),
                    unresolved=sum(v is None for case in cases for v in case))
    cases = []
    for row, key, answers in zip(rows, keys(cohort), outputs, strict=True):
        side = direct_side(row, key)
        cases.append((answers[side], answers[1-side]))
    return dict(total=counts(cases), groups=[counts(cases[i:i+8]) for i in (0, 8, 16)],
                digest=digest(outputs))


def evaluate(run, cohort, reference=False):
    rows = stories(cohort)
    outputs = [run(lines, story["question"]) for story in rows for lines in histories(story)]
    pairs = []
    visible = []
    for i, (story, key) in enumerate(zip(rows, keys(cohort), strict=True)):
        side = direct_side(story, key)
        pair = [study.item(outputs[2*i+j], key[which], lines, reference)
                for j, (which, lines) in enumerate(zip(("a", "b"), histories(story), strict=True))]
        # Fixed order in summaries = asserted, then not asserted.
        pairs.append([pair[side], pair[1-side]])
        # Separately credit a visible integer even without a candidate.
        # The stricter table still requires a property and a proposal.
        answers = []
        for j, which in enumerate(("a", "b")):
            row = outputs[2*i+j]
            value = row["value"]
            if not reference and value is None:
                value = plain.integer(row["spoken"])
            expected = key[which][1]
            right = type(value) is type(expected) and value == expected
            answers.append((right, type(value) is int and not right, value is None))
        visible.append(answers)
    total = study.summarize(pairs)
    timing = report.timing(outputs)
    if total["value"]:
        timing["ms_per_value"] = round(timing["seconds"]*1000 / total["value"], 4)
    literal = dict(pairs=sum(a[0] and b[0] for a, b in visible),
                   right=sum(r[0] for p in visible for r in p),
                   wrong_numbers=sum(r[1] for p in visible for r in p),
                   unscored=sum(r[2] for p in visible for r in p))
    return dict(total=total, visible=literal, timing=timing,
                groups=[study.summarize(pairs[i:i+8]) for i in (0, 8, 16)],
                direct=sum(p[0]["correct"] for p in pairs), excluded=sum(p[1]["correct"] for p in pairs),
                setup_fallbacks=sum(r.get("fallbacks", 0) for r in outputs),
                setup_digits=sum(r.get("setup_digits", 0) for r in outputs),
                codes="".join("+" if v["correct"] else "-" if v["abstained"] else "x"
                              for pair in pairs for v in pair),
                digest=digest([r["spoken"] for r in outputs]))


def chat(cohort):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from dialogue import Chat
    from . import endorsement, scope_sparse, support
    from .support_repeat import Together

    torch.set_num_threads(1)
    start = perf_counter_ns()
    reader = support.Reader(scope_sparse.Sparse())
    methods = endorsement.methods()
    load_ms = (perf_counter_ns()-start)/1e6
    baseline = crossed.scripts(Chat)
    results = {}
    for name, predict in [("default", None), *methods.items()]:
        def factory():
            if predict is None:
                return Chat()
            return Chat(candidate=support.Candidate(reader, identify=Together(),
                                                    endorsed=None if name == "accept" else predict))

        def run(lines, question):
            return scope_eval.chat_request(factory, lines, question)

        fresh = evaluate(run, cohort)
        old = study.evaluate(run, **SOURCE)
        after = crossed.scripts(factory)
        results[name] = dict(fresh=fresh, previous=old["total"], previous_digest=old["digest"],
                             changed=crossed.regressions(baseline, after),
                             denial=after["denial_after_fact"][-2:],
                             classifier=None if predict is None else classify(predict, cohort))
    return dict(methods=results, load_ms=round(load_ms, 4), weights=endorsement.PINS)


def reference(cohort):
    import torch
    from experiments import long_reference
    from experiments.owner_choice.reference import decode

    torch.set_num_threads(1)
    with torch.inference_mode():
        pins = long_reference.files()
        start = perf_counter_ns()
        generate, system = long_reference.load()
        system["load_ms"] = round((perf_counter_ns()-start)/1e6, 4)

        def request(lines, q):
            start = perf_counter_ns()
            turns = long_reference.conversation(PROMPT, "\n".join([*lines, q]))
            (spoken, cut), = generate([turns])
            answer = "conflict" if not cut and spoken.strip() == "CONFLICT" else decode(spoken, cut)
            return dict(ns=perf_counter_ns()-start, spoken=spoken,
                        value=None if answer in ("ask", "refuse") else answer,
                        evidence=(), setup_hits=0, attribute=None)
        return dict(files=pins, system=system, prompt=PROMPT,
                    fresh=evaluate(request, cohort, reference=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = dict(check=check, reference=reference, chat=chat)
    parser.add_argument("mode", choices=modes)
    parser.add_argument("cohort", choices=COHORTS)
    args = parser.parse_args()
    with plain.offline():
        result = modes[args.mode](args.cohort)
    print(json.dumps(result, sort_keys=True, indent=2))
