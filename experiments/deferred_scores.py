"""Independent scoring of the post-freeze conversations. No model receives this module."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json

import system_cases as cases

HERE = cases.HERE
FREEZE = "70dcbda5212ab52bc3c94044832e58b565da4165efb9a2b3dc71b57b8500c5a0"
INPUT = "cafe9c4de365c4903b16919548a1f13cc5aa3500a5223020620d68ce98bf00a0"
LABELS = "5c2fb47c7a5644b48048d7f7b5cae682d43a716b91ea71a244fb38b0d11be47e"
FROZEN = ("deferred_chat.py", "deferred_reader.py", "deferred_state.py", "deferred_fit.py",
          "deferred_context.py", "deferred_lessons.json", "system_worker.py",
          "results/deferred_expanded.json", "results/deferred_fit.json")


def frozen():
    hashes = {(HERE/f).name: sha256((HERE/f).read_text(encoding="utf8").encode()).hexdigest()
              for f in FROZEN}
    return sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def load():
    messages = cases.pinned(HERE/"deferred_inputs.json", INPUT)
    keys = cases.pinned(HERE/"deferred_keys.json", LABELS)
    if (len(messages) != 32 or len(keys) != len(messages) or
            any(not 3 <= len(lines) <= 5 for lines in messages)):
        raise ValueError("Unmatched deferred schedule")
    for i, (lines, key) in enumerate(zip(messages, keys, strict=True)):
        value = key["answer"]
        if (not key["unit"] or not key["why"].strip()
                or (i < 24 and (type(value) is not int or value < 1))
                or (i >= 24 and value is not None)):
            raise ValueError("Unmatched key")
        if i < 16 and i%2 and (lines[-1] != messages[i-1][-1] or value == keys[i-1]["answer"]):
            raise ValueError("Invalid reversal")
    return messages, keys


def verdicts(values, keys):
    codes = ""
    for value, key in zip(values, keys, strict=True):
        expected = key["answer"]
        if expected is None:
            codes += "." if value is None else "!"
        else:
            codes += "u" if value is None else "c" if expected == value else "w"
    if len(codes) != 32 or set(codes[24:])-set("!."):
        raise ValueError("Invalid denominator")
    return dict(codes=codes, **cases.counts(codes[:24]), extra=codes.count("!"),
                pairs=sum(codes[i:i+2] == "cc" for i in range(0, 16, 2)),
                revised_amount=codes[16:20].count("c"), revised_rate=codes[20:24].count("c"))


def order_only(lines):
    """No trained weights, utterance classes, negatives or corrections. First two units."""
    from deferred_reader import scan
    first = scan(lines[0])
    if first is None or len(first.numbers) < 2:
        return None
    terms = {}
    for n in first.numbers[:2]:
        if n.index+1 >= len(first.words) or n.value <= 0:
            return None
        terms[first.words[n.index+1]] = n.value
    last = scan(lines[-1], terms)
    if not last or len(terms) != 2:
        return None
    wanted = next((w for w in last.words if w in terms), None)
    if wanted is None:
        return None
    source, = terms.keys()-{wanted}
    target = last.names[0] if last.names else None
    for raw in lines[1:-1]:
        row = scan(raw, terms)
        if row and row.numbers and source in row.words:
            index = 0 if not target else row.names.index(target) if target in row.names else None
            if index is not None and index < len(row.numbers):
                return Fraction(row.numbers[index].value*terms[wanted], terms[source])
    return None


def current(state):
    return state[1] if state and state[0] == "deferred" else None


def ablate(state, mode):
    """Counterfactual on already emitted claims only, never a replacement Chat response."""
    frame = current(state)
    if not frame or not frame["claim"]:
        return None
    owner, _ = frame["claim"]
    amounts = frame["amounts"]
    if mode == "first":
        owner = amounts[0][0]
    if mode == "stale":
        amounts = amounts[::-1]
    amount = dict(amounts)[owner]
    left, right = frame["rates"][0 if mode == "stale" else -1]
    if right[4] == amount[4]:
        left, right = right, left
    if mode == "reverse":
        left, right = right, left
    return Fraction(amount[3]*right[3], left[3])


def owner(name):
    return name.removeprefix("name:")


def evidence(history, key):
    """Audit every observed write, even if an interrupt later discards the frame."""
    observed = set()
    claim = None
    for state in history:
        frame = current(state)
        if frame:
            for pair in frame["rates"]:
                for turn, _, _, value, word, _ in pair:
                    observed.add((turn, value, word, "rate"))
            for who, (turn, _, _, value, word, _) in frame["amounts"]:
                observed.add((turn, value, word, owner(who)))
            claim = frame["claim"]
        else:
            claim = None
    expected = {tuple(x) for x in key["facts"]}
    return dict(writes=len(observed), bad=len(observed-expected), missed=len(expected-observed),
                claimed=int(bool(claim)), wrong_target=int(bool(claim and owner(claim[0]) != key["target"])))


def evaluate(lines, replies, states, keys):
    values = []
    bad = []
    writes = Counter()
    correct_units = ""
    premature = 0
    digits = []
    for i, (messages, answers, trace, key) in enumerate(zip(lines, replies, states, keys, strict=True), 1):
        if len(messages) != len(trace) or len(trace) != len(answers):
            raise ValueError("Incomplete conversation")
        here = evidence(trace, key)
        writes.update(here)
        if here["bad"]:
            bad.append(i)
        value = cases.numeric(answers[-1])
        values.append(value)
        if cases.unparsed_number(answers[-1]):
            digits.append(i)
        premature += sum(cases.numeric(reply) is not None for reply in answers[:-1])
        if key["answer"] is not None:
            valid = (value == key["answer"]
                     and cases.result_unit(answers[-1]) == key["unit"].casefold())
            correct_units += "+" if valid else "-"
    diagnostic = {name: verdicts([ablate(x[-1], name) for x in states], keys)
                  for name in ("original", "stale", "first", "reverse")}
    return dict(numeric=verdicts(values, keys), number_and_unit=correct_units.count("+"),
                unit_hits=correct_units, bad_write_histories=bad, deferred_evidence=dict(writes),
                question_marks=sum(t.rstrip().endswith("?") for row in replies for t in row),
                unparsed_final_digits=digits, unknown_unparsed_digits=sum(i > 24 for i in digits),
                premature_answers=premature,
                controls_on_deferred_claims=diagnostic,
                seal=cases.suite.digest(list(zip(replies, states, strict=True))))


SEALS = "a9f43a0573dda1f8401f5ed729744efc2bd181cc29f0212f4edb5b292b738f25"


def seals():
    if frozen() != FREEZE:
        raise ValueError("Reader policy changed after the pre-evaluation freeze")
    return cases.pinned(HERE/"deferred_seals.json", SEALS)
