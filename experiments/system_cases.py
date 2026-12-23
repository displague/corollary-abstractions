"""Opened, evaluator-only workloads for ADR 0151. No scoring data enters Chat."""

from collections import Counter
from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from owner_replay.observer_retention import exchanges
import public_chat as public
import whole_chat as suite

HERE = Path(__file__).resolve().parent
LANGUAGE = ("SVAMP", "object_counting")
FORMAL = ("multistep_arithmetic_two", "boolean_expressions")
PEOPLE = "86a12084bbf022b0ca166d591b5d803d1653b135b9ac4252673de6f9d2f5bd63"
KEYS = "3e1581338352b7a6486e8a080ed0f687c39e27fec24e2711011292945d0b3aef"
REFERENCE = "191620040b89376286424f6d1e7361ecc852b769b9860afec1aab369f0ce7cba"
INTEGRATION = "c350a80d67f303df1f13837958ee0e851544f9a1d0723c1e266c7475a8c3a858"
LABELS = "19bf6eb9467d45d753076e78fe027b5d5ae6decec46b8ff6b5d164c307e898b6"
ROLES = "44b144036023fcfdc59265609d990ecce71f3f45116677f3614b56aae8339da9"
SPANS = "76f31435a29e203db928ad08a25e212e09275a1a62bfb05239fdb54154cc1835"


def pinned(path, expected):
    raw = path.read_text(encoding="utf8").encode()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Changed evidence in {path.name}")
    return json.loads(raw)


def schedule():
    from portion_loss import EDITS
    from experiments.people_reference import INPUT
    from people_score import KEYS as label_pin

    if (INPUT, label_pin) != (PEOPLE, KEYS):
        raise ValueError("Changed people study")
    histories = pinned(HERE/"people_blind.json", PEOPLE)
    if len(histories) != 72 or any(len(lines) != 3 for lines in histories):
        raise ValueError("Invalid people histories")
    suite.validate_cases(suite.CASES)
    scripts = {case.name: case.turns for case in suite.CASES}
    probes = exchanges(suite.QUESTION)
    edits = [(suite.QUESTION, text) for text, _, _ in EDITS]
    groups = dict(scripts=list(scripts.values()),
                  probes=[tuple(text for text, _ in rows) for rows in probes.values()],
                  corrections=edits, people=histories)
    datasets = {task: public.cases(task) for task in public.PINS}
    groups.update({task: [(question,) for question, _ in rows] for task, rows in datasets.items()})
    groups["integration"] = pinned(HERE/"integration_inputs.json", INTEGRATION)
    manifest = dict(scripts=[asdict(c) for c in suite.CASES], probes=probes, edits=EDITS,
                    people=PEOPLE, keys=KEYS, public={k: v[2] for k, v in public.PINS.items()})
    return groups, datasets, manifest


def counts(codes):
    if set(codes) - set("cwu"):
        raise ValueError("Bad public outcomes")
    scored = len(codes) - codes.count("u")
    return dict(total=len(codes), correct=codes.count("c"), wrong=codes.count("w"),
                unscored=codes.count("u"), coverage=round(scored/len(codes), 5))


def totals(codes):
    if set(codes) != set(LANGUAGE + FORMAL):
        raise ValueError("Missing or unregistered task")
    result = {}
    for task, (_, n, _) in public.PINS.items():
        if len(codes[task]) != n:
            raise ValueError(f"Missing outcomes for {task}")
        result[task] = counts(codes[task])
    for name, tasks in (("language", LANGUAGE), ("formal", FORMAL), ("all", LANGUAGE + FORMAL)):
        result[name] = counts("".join(codes[k] for k in tasks))
    return result


def reference():
    record = pinned(HERE/"results/long_reference.json", REFERENCE)
    tasks = record["tasks"]
    codes = {k: t["outcomes"] for k, t in tasks.items()}
    scores = totals(codes)
    for name, data in tasks.items():
        if data["source"] != public.PINS[name][2] or any(
                data[k] != scores[name][k] for k in ("correct", "wrong", "total", "unscored")):
            raise ValueError("Unmatched public reference")
    return dict(archive=REFERENCE, revision=record["system"]["revision"],
                instruction=record["instruction"], public=scores), codes


def grade(reply, gold):
    value = public.extract(reply)
    return "u" if value is None else "c" if value == gold else "w"


def numeric(reply):
    """Also recognize the original share renderer. Never take the input portion as the result."""
    match = re.fullmatch(rf"For my share of {public.NUMBER} [a-z ]+, that works out to "
                         rf"({public.NUMBER}) [a-z ]+\.", reply)
    return public.parse(match[1]) if match else public.extract(reply)


def unparsed_number(reply):
    return numeric(reply) is None and any(c.isdigit() for c in reply)


def result_unit(reply):
    """Unit following the accepted answer in each renderer, excluding premise quantities."""
    if numeric(reply) is None:
        return None
    n, rate, span = public.NUMBER, public.RATE, public.SPAN
    for pattern in (rf"I get {n} ([^\W\d_]+) from .+",
                    rf"At {rate} for {span}, that would be {n} ([a-z]+)\.",
                    rf"That's {n} ([a-z]+) in {span} at {rate}\.",
                    rf"For my share of {n} [a-z ]+, that works out to {n} ([a-z ]+)\."):
        match = re.fullmatch(pattern, reply)
        if match:
            return match[1].casefold()
    return None


def scripts(replies):
    codes = {c.name: suite.score(c, answers)
             for c, answers in zip(suite.CASES, replies, strict=True)}
    complete = [name for name, marks in codes.items() if suite.complete(marks)]
    return dict(codes=codes, complete=len(complete), total=len(codes),
                protected_failed=[c.name for c in suite.CASES if c.protected and c.name not in complete],
                prohibited=sum(t.count("!") for t in codes.values()))


def probe_scores(replies, manifest):
    result = {}
    for (name, script), answers in zip(manifest["probes"].items(), replies, strict=True):
        marks = ""
        for (_, expected), reply in zip(script, answers, strict=True):
            if expected is None:
                marks += "-"
            elif name == "recipe":
                # "3 eggs" in an echoed ingredient list is not an answer.
                valid = (reply.startswith(f"I get {expected} from ")
                         or reply.endswith(f"that works out to {expected}."))
                marks += "+" if valid and numeric(reply) == Fraction(expected.split()[0]) else "x"
            else:
                pattern = r"(?<![\w.,/+−-])" + re.escape(expected) + r"(?![\w/])"
                marks += "+" if re.search(pattern, reply) else "x"
        result[name] = marks
    return result


def people_scores(replies):
    keys = pinned(HERE/"people_keys.json", KEYS)
    by_kind = {}
    codes = ""
    for row, key in zip(replies, keys, strict=True):
        reply = row[-1]
        value = numeric(reply)
        if key["answer"] is None:
            mark = "!" if value is not None else "d" if unparsed_number(reply) else "."
        else:
            mark = "u" if value is None else "c" if value == key["answer"] else "w"
        codes += mark
        by_kind.setdefault(key["kind"], Counter())[mark] += 1
    return dict(codes=codes, by_kind=by_kind, answerable=counts("".join(c for c in codes if c in "cwu")),
                extra=codes.count("!"), unknown_unparsed_digits=codes.count("d"), no_number=codes.count("."),
                unparsed_digits=sum(unparsed_number(r[-1]) for r in replies))


def integration(lines, replies, states):
    keys = pinned(HERE/"integration_keys.json", LABELS)
    if Counter(k["kind"] for k in keys) != dict(allocation=16, correction=8, unsupported=8):
        raise ValueError("Wrong integration denominators")
    pairs = {}
    codes = ""
    by_kind = {}
    changed, opened, lost, digits, last = [], [], [], [], 0
    for i, (history, answers, trace, key) in enumerate(zip(lines, replies, states, keys, strict=True)):
        kind, gold, pair = key["kind"], key["answer"], key["pair"]
        if (not key["why"].strip() or not key["unit"] or (pair is None) != (kind != "allocation")
                or (gold is None) != (kind == "unsupported")
                or (gold is not None and (type(gold) is not int or gold <= 0))):
            raise ValueError("Invalid independent key")
        if pair is not None:
            pairs.setdefault(pair, []).append(i)
        if trace[0] is not None:
            opened.append(i+1)
        if any(a is not None and b is None for a, b in zip(trace, trace[1:])):
            lost.append(i+1)
        if any(a is not None and b is not None and a != b for a, b in zip(trace, trace[1:])):
            changed.append(i+1)
        if any(unparsed_number(a) for a in answers):
            digits.append(i+1)
        value = numeric(answers[-1])
        if gold is None:
            mark = "!" if value is not None else "d" if unparsed_number(answers[-1]) else "."
        else:
            mark = "u" if value is None else "c" if value == gold else "w"
            last += public.controls([(" ".join(history), gold)])["last_literal"]
        codes += mark
        by_kind.setdefault(kind, Counter())[mark] += 1
    if len(pairs) != 8 or any(len(p) != 2 for p in pairs.values()):
        raise ValueError("Missing reversal")
    for a, b in pairs.values():
        if lines[a][-1] != lines[b][-1] or keys[a]["answer"] == keys[b]["answer"]:
            raise ValueError("Invalid reversal")
    # Keep the pre-opening seal (values, program, target and units) distinct
    # from the new full word-sensitive problem trace.
    projection = [[s[:5] if s else None for s in row] for row in states]
    return dict(codes=codes, by_kind=by_kind, last_literal=last,
                answerable=counts("".join(c for c in codes if c in "cwu")),
                extra=codes.count("!"), unknown_unparsed_digits=codes.count("d"),
                complete_pairs=sum(codes[a] == codes[b] == "c" for a, b in pairs.values()),
                opened=opened, cleared=lost, replaced=changed,
                replaced_outside_edits=[i for i in changed if keys[i-1]["kind"] != "correction"],
                any_unparsed_digits=digits,
                seal=suite.digest(list(zip(replies, projection, strict=True))))


def supplied(lines):
    """Opened, supplied-role controls. None of these receive a vote in chat."""
    from rate_relation import Address, Relation

    roles = pinned(HERE/"integration_roles.json", ROLES)
    spans = pinned(HERE/"integration_spans.json", SPANS)
    keys = pinned(HERE/"integration_keys.json", LABELS)
    results = {}
    for mode in ("linked", "first_owner", "reverse_rate", "no_updates"):
        codes, unavailable, pairs = "", [], {}
        for i, (messages, row, key, positions) in enumerate(zip(lines, roles, keys, spans, strict=True)):
            rates = [row["rate"]]
            if row["replace"] and mode != "no_updates":
                rates.append(row["replace"])
            links = [(Address(*a), Address(*b)) for a, b in rates]
            if mode == "reverse_rate":
                links = [(b, a) for a, b in links]
            observations = [(name, Address(*p)) for name, p in row["amounts"]]
            if mode == "no_updates":
                observations = list(dict(reversed(observations)).items())
                observations.sort(key=lambda r: r[1])
            target = observations[0][0] if observations and mode == "first_owner" else row["target"]
            relation = Relation(tuple(links), tuple(observations))
            if relation.bind(messages, positions) is None:
                unavailable.append(i+1)
            answer = relation.answer(target, messages, positions)
            if answer and not relation.verifies(target, messages, positions, answer):
                raise ValueError("Unverified answer")
            if key["answer"] is None:
                mark = "!" if answer else "."
            else:
                mark = "u" if not answer else "c" if answer.value == key["answer"] else "w"
            codes += mark
            if key["pair"] is not None:
                pairs.setdefault(key["pair"], []).append(mark)
        results[mode] = dict(codes=codes, unavailable=unavailable, extra=codes.count("!"),
                             complete_pairs=sum(p == ["c", "c"] for p in pairs.values()),
                             **counts("".join(c for c in codes if c in "cwu")))
    return dict(roles=ROLES, spans=SPANS, results=results)


def score(replies, datasets, manifest):
    codes = {}
    digits = {}
    for task, pairs in datasets.items():
        answers = [r[0] for r in replies[task]]
        codes[task] = "".join(grade(a, y) for a, (_, y) in zip(answers, pairs, strict=True))
        digits[task] = sum(t == "u" and any(c.isdigit() for c in a)
                           for t, a in zip(codes[task], answers, strict=True))
    corrections = "".join(grade(row[-1], n) for row, (_, _, n) in
                          zip(replies["corrections"], manifest["edits"], strict=True))
    return dict(scripts=scripts(replies["scripts"]), probes=probe_scores(replies["probes"], manifest),
                corrections=corrections, people=people_scores(replies["people"]),
                public=totals(codes), public_unparsed_digits=digits), codes


def transitions(left, right):
    """Pair every row. Equal totals can hide a lost answer and a gained one."""
    changes = [(i, a + ">" + b) for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b]
    return dict(counts=dict(Counter(code for _, code in changes)), paired_sha256=suite.digest(changes))


def compare(before, after):
    def turns(group):
        a, b = before[group], after[group]
        if group == "scripts":
            a, b = a["codes"], b["codes"]
        if a.keys() != b.keys():
            raise ValueError("Unmatched scripts")
        return {f"{k}/{i}": x+">"+y for k in a
                for i, (x, y) in enumerate(zip(a[k], b[k], strict=True), 1) if x != y}

    return dict(scripts=turns("scripts"), probes=turns("probes"),
                corrections=transitions(before["corrections"], after["corrections"]),
                people=transitions(before["people"]["codes"], after["people"]["codes"]),
                integration=transitions(before["integration"]["codes"], after["integration"]["codes"]),
                public={k: transitions(before["codes"][k], after["codes"][k]) for k in public.PINS})
