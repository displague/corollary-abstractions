"""Independent reference-side checks for the first population of ADR 0166.

No worker imports. The author worlds supply roles, ordered identities and
mapping bits. This is a privileged exact join, not a language interpreter.
`load()` returns the frozen shuffled histories and expected keys. Call
`check_readings()` separately AFTER capture to open the independent reader seal.

Turn indices and character offsets are zero-based, with exclusive end. A
span retains the literal slice, content-addressed episode digest and
source-turn revision (0 for each original immutable message). Assignments are in world person order,
including both directions even when the query only asks about one person.
`reference_witness(key)` describes the required shape of a proposed witness;
`verify_witness(history, key, witness)` raises EvidenceError unless that full
proposal satisfies source addresses, exact rate and inverse, both assignments,
query identity, and scope, including missing meanings. It checks a supplied
trace, not natural-language replies or the authority to store facts.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent / "lesson_use"
# SHA-256 over the bytes with canonical LF line endings as stored in Git.
SEALS = {
    "histories.jsonl": "27717e69138fe79806568b47d17053aece1719fd43792479f81766db2302fa70",
    "first_key.json": "f3da814f44adef2e01552729e72e0460feaa71e86f89baefdfe63c1e70afce7d",
    "worlds_a.json": "1f624d6e979602afcc67459e4f66d09f526208e8c04a2ec3045b7902acc735ac",
    "worlds_b.json": "4cc764e2e11385e9d6837965abf0f820d678d37246cd1d0c05570f138641293d",
    "lessons_a.json": "a16e3a8ac565a330477cd8b320110d26cb17c2862f139093ea810fa46418c059",
    "lessons_b.json": "4edeab555611383bf38f5b4fd3d7d894c9acff7f020dc9721f0447e86c4cb2b5",
}
READING_SEAL = "e0336c7139ac548d69b2b22f27349cb2980f7ddcd40b7c948a41bf7595938ca3"
TOKEN = re.compile(r"[A-Za-z]+|[0-9]+")
LABEL_FIELDS = ("target", "other", "amount", "other_amount", "answer", "other_answer", "unit")
WITNESS_FIELDS = ("episode", "revision", "status", *LABEL_FIELDS, "source", "divisor",
                  "output", "question", "rate", "assignments", "missing")


class EvidenceError(ValueError):
    """The proposal or population did not meet a registered obligation."""


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def episode_id(history):
    return sha256(canonical(history).encode("ascii")).hexdigest()


def read_sealed(root, name):
    data = (Path(root) / name).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == SEALS[name], f"source seal failed: {name}")
    return data


def tokens(text):
    return [match[0].casefold() for match in TOKEN.finditer(text)]


def spans(history, turn, value):
    return [dict(episode=episode_id(history), revision=0, turn=turn,
                 start=match.start(), end=match.end(), text=match[0])
            for match in TOKEN.finditer(history[turn]) if match[0].casefold() == str(value).casefold()]


def span(history, turn, value):
    matches = spans(history, turn, value)
    require(len(matches) == 1, f"expected one source occurrence of {value} at turn {turn}")
    return matches[0]


def amount_unit(history, amount_span, unit):
    """Associate the supplied source unit to the literal's following token."""
    turn = amount_span["turn"]
    following = TOKEN.search(history[turn], amount_span["end"])
    require(following is not None, "missing source unit after amount")
    result = [item for item in spans(history, turn, unit) if following.start() == item["start"]]
    require(len(result) == 1, "amount and source unit addresses disagree")
    return result[0]


def valid_world(world, lessons, index, names, aliases):
    people, tags, marks = world["people"], world["aliases"], world["marks"]
    source, unit = world["units"]
    numbers = world["rate"] + world["amounts"]
    require(all(len(world[name]) == 2 for name in
                ("people", "aliases", "marks", "rate", "amounts", "units", "questions")),
            "world arity")
    words = people + tags + marks + [source, unit]
    require(all(re.fullmatch(r"[A-Za-z]+", word) for word in words)
            and all(word.islower() for word in tags + marks)
            and len(set(word.casefold() for word in words)) == len(words), "distinct source roles")
    require(not names.intersection(people) and not aliases.intersection(tags)
            and not set(tags).intersection({"tavin", "sorel"})
            and not set(people).intersection({"Nia", "Jem"}), "duplicate or illustration identity")
    names.update(people)
    aliases.update(tags)
    require(all(type(n) is int and n > 0 for n in numbers) and len(set(numbers)) == 4,
            "distinct positive literals")
    divisor, output = world["rate"]
    amounts = world["amounts"]
    answers = [n * output // divisor for n in amounts]
    require(all(n * output % divisor == 0 for n in amounts)
            and len(set(answers + numbers)) == 6, "distinct exact outputs")
    require(len(lessons) == 5 and len(set(lessons)) == 5, "lesson population")
    bags = [Counter(tokens(lesson)) for lesson in lessons]
    require(all(bag == bags[0] for bag in bags[:4])
            and len(tokens(lessons[4])) == len(tokens(lessons[0])), "lesson token bags")
    forbidden = {word.casefold() for word in people + [source, unit]}
    require(all(not forbidden.intersection(bag) and not any(word.isdecimal() for word in bag)
                for bag in bags), "forbidden lesson content")
    require(not set(tags + marks).intersection(bags[4]), "filler mentions a relevant tag or mark")
    pair = world["questions"]
    for person, question in zip(people, pair, strict=True):
        require(len(spans([question], 0, person)) == 1
                and span([question], 0, person)["text"] == person, "question identity")
    # The registered index encodes person-zero's alias and the first amount's mark.
    require(index in range(4), "world index")


def make_key(history, writer, index, person, direct, condition, world, first):
    offset = int(condition != 0)
    rate_turn, mark_turn, assignment_turn, question_turn = range(offset, offset + 4)
    people, marks, tags = world["people"], world["marks"], world["aliases"]
    divisor, output = world["rate"]
    source, unit = world["units"]
    amounts = world["amounts"]
    rate = {name: span(history, rate_turn, value) for name, value in
            (("divisor", divisor), ("output", output), ("source", source), ("unit", unit))}
    question = {"target": span(history, question_turn, people[person]),
                "unit": span(history, question_turn, unit)}
    unresolved = not direct and condition < 2
    swapped = not direct and condition >= 4
    missing = []
    assignments = []
    lessons = []
    if condition >= 2:
        for alias_index, alias in enumerate(tags):
            lessons.append({"alias": span(history, 0, alias),
                            "mark": span(history, 0, marks[alias_index ^ int(condition >= 4)])})
    for owner_index, owner in enumerate(people):
        alias_index = owner_index ^ (index // 2)
        use = marks[alias_index] if direct else tags[alias_index]
        assignment = {"person": span(history, assignment_turn, owner),
                      "reference": span(history, assignment_turn, use)}
        if unresolved:
            missing.append(assignment)
            continue
        mark_index = alias_index ^ int(swapped)
        mark = marks[mark_index]
        amount = amounts[mark_index ^ (index % 2)]
        amount_span = span(history, mark_turn, amount)
        marked_amount = {"mark": span(history, mark_turn, mark),
                         "amount": amount_span, "unit": amount_unit(history, amount_span, source)}
        answer = amount * output // divisor
        assignments.append(dict(person=owner, use=use, mark=mark, amount=amount, answer=answer,
                                assignment=assignment, lesson=None if direct else lessons[alias_index],
                                marked_amount=marked_amount))
    if unresolved:
        amount = other_amount = answer = other_answer = None
    else:
        amount, other_amount = (assignments[i]["amount"] for i in (person, 1-person))
        answer, other_answer = (assignments[i]["answer"] for i in (person, 1-person))
        mapping = "B" if swapped else "A"
        require([row["answer"] for row in assignments] == first[mapping], "first key disagrees")
    return dict(writer=writer, index=index, person=person, direct=direct, condition=condition,
                target=people[person], other=people[1-person], amount=amount, other_amount=other_amount,
                answer=answer, other_answer=other_answer, divisor=divisor, output=output, unit=unit,
                source=source, question=question, rate=rate, status="unresolved" if unresolved else "supported",
                assignments=assignments, missing=missing, lessons=lessons,
                revision=0, episode=episode_id(history))


def check_population(histories, expected):
    require(len(histories) == len(expected) == 192, "missing or extra histories")
    require(all(isinstance(history, list) and 5 <= len(history) <= 6
                and all(isinstance(turn, str) and len(turn) <= 1600 and len(tokens(turn)) <= 56
                        for turn in history) and history[-1] == "Why?" for history in histories),
            "history limits")
    require(sum(map(len, histories)) == 1120, "wrong turn count")
    require(len({episode_id(history) for history in histories}) == 192, "duplicated history")
    require(histories == expected, "history differs from registered schedule or literal source")


def load(root=ROOT):
    """Check the author freezes, construct the exact join, align to the shuffle.

    Keeps the independent blind reading seal closed. Source inputs have LF
    digests, allowing canonical LF conversion on Windows checkouts.
    """
    root = Path(root)
    first = json.loads(read_sealed(root, "first_key.json"))
    histories = [json.loads(line) for line in read_sealed(root, "histories.jsonl").splitlines()]
    expected, keys = [], []
    names, aliases = set(), set()
    for writer in ("a", "b"):
        worlds = json.loads(read_sealed(root, f"worlds_{writer}.json"))
        lessons = json.loads(read_sealed(root, f"lessons_{writer}.json"))
        require(len(worlds) == len(lessons) == len(first[writer]) == 4, "writer coverage")
        for index, (world, lesson_set, first_case) in enumerate(zip(worlds, lessons, first[writer], strict=True)):
            valid_world(world, lesson_set, index, names, aliases)
            conditions = [None, lesson_set[4], *lesson_set[:4]]
            for person in range(2):
                for direct in (False, True):
                    suffix = [world["rate_text"], world["marks_text"],
                              world["direct_text" if direct else "alias_text"], world["questions"][person], "Why?"]
                    for condition, teaching in enumerate(conditions):
                        history = suffix.copy() if teaching is None else [teaching, *suffix]
                        expected.append(history)
                        keys.append(make_key(history, writer, index, person, direct, condition, world, first_case))
    order = sorted(range(len(expected)), key=lambda row: sha256(f"lesson-0166/{row}".encode("utf8")).digest())
    check_population(histories, [expected[row] for row in order])
    keys = [keys[row] for row in order]
    return histories, keys


def reference_witness(key):
    """Shape of a fully supplied conditional witness; never a worker input."""
    # JSON round trip detaches returned addresses from the expected key.
    return json.loads(canonical({field: key[field] for field in WITNESS_FIELDS}))


def check_address(history, episode, address):
    require(address.get("episode") == episode and type(address.get("revision")) is int
            and address["revision"] == 0, "stale source address")
    turn, start, end = (address.get(field) for field in ("turn", "start", "end"))
    require(all(type(value) is int for value in (turn, start, end))
            and 0 <= turn < len(history)
            and 0 <= start < end <= len(history[turn]), "invalid source offsets")
    require(history[turn][start:end] == address.get("text"), "wrong source span")


def check_addresses(history, episode, value):
    if isinstance(value, dict):
        if "turn" in value:
            check_address(history, episode, value)
        else:
            for child in value.values():
                check_addresses(history, episode, child)
    elif isinstance(value, list):
        for child in value:
            check_addresses(history, episode, child)


def verify_witness(history, key, witness):
    """Fail closed on a stale, ambiguous, incomplete or wrong supplied witness."""
    episode = episode_id(history)
    require(isinstance(witness, dict), "missing proposed witness")
    require(episode == key["episode"] and witness.get("episode") == episode
            and type(witness.get("revision")) is int and witness["revision"] == key["revision"] == 0,
            "stale episode, key or revision")
    check_addresses(history, episode, witness)
    # Explicit arithmetic and inverse checks on *both* assignments, separately
    # from the expected key comparison. Keep bool, int and null distinct.
    if key["status"] == "supported":
        assignments = witness.get("assignments")
        require(witness.get("status") == "supported" and isinstance(assignments, list)
                and len(assignments) == 2 and all(isinstance(row, dict) for row in assignments),
                "both supported assignments required")
        divisor, output = witness.get("divisor"), witness.get("output")
        require(type(divisor) is int and type(output) is int and min(divisor, output) > 0,
                "positive exact rate required")
        for row in assignments:
            amount, answer = row.get("amount"), row.get("answer")
            require(type(amount) is int and type(answer) is int and min(amount, answer) > 0,
                    "positive exact quantities required")
            require(amount * output == answer * divisor and answer * divisor // output == amount,
                    "rate or inverse does not balance")
        require(all(isinstance(row.get("person"), str) for row in assignments)
                and {row["person"] for row in assignments} == {key["target"], key["other"]},
                "two distinct requested and other owners required")
    else:
        require(witness.get("status") == "unresolved" and witness.get("assignments") == []
                and all(witness.get(field) is None for field in
                        ("amount", "other_amount", "answer", "other_answer")), "invented unresolved link or answer")
    require(canonical(witness) == canonical(reference_witness(key)),
            "witness disagrees with source roles, lesson, owner, rate, units or premise addresses")
    return True


def check_readings(histories, keys, root=ROOT):
    """Open the canonical blind-reader JSONL seal, only after all capture.

    Each row is the seven-item array in LABEL_FIELDS order. Require both the
    data digest and independent label agreement. Caller alignment must be the
    registered shuffle returned by load().
    """
    source_histories, source_keys = load(root)
    check_population(histories, source_histories)
    require(canonical(keys) == canonical(source_keys), "keys differ from sealed author reference")
    lines = (Path(root) / "readings.jsonl").read_bytes().splitlines()
    readings = [json.loads(line) for line in lines]
    require(len(readings) == 192 and all(isinstance(row, list) and len(row) == len(LABEL_FIELDS)
                                       for row in readings), "missing or malformed reader labels")
    normalized = "".join(canonical(row) + "\n" for row in readings).encode("ascii")
    require(sha256(normalized).hexdigest() == READING_SEAL, "independent reading seal failed")
    for row, key in zip(readings, keys, strict=True):
        require(canonical(row) == canonical([key[field] for field in LABEL_FIELDS]),
                f"independent reading disagreement: {key['episode']}")
    return len(readings)
