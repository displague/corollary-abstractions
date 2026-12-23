"""Screen candidate MAWPS examples without publishing or scoring their text.

Source: https://github.com/arkilpatel/SVAMP/tree/78e727689e1c1bebfc4be39c446898e8e10b0518/data
Both fold0 partitions of MAWPS supply candidate training data. Both
partitions of ASDiv-A are exclusions only. Never evaluate on MAWPS here.

Before screening, predict 700 to 1,100 usable MAWPS binary prompts before
deduplication, at least one repeated masked prompt, at least one cross-source
exclusion at Jaccard 1/2 and additional removals under 1/3. Expect at least
300 surviving prompts under the stricter screen. Source identity, repeated
wording and similar quantities alone cannot establish common ancestry.
"""

from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re

if __package__:
    from . import role_data
    from .operation_program import Program, Python
    from .quantity_literals import NUM
else:
    import role_data
    from operation_program import Program, Python
    from quantity_literals import NUM

ROOT = Path(__file__).resolve().parents[1]/"data_sources"/"archives"/"role-source"
REVISION = "78e727689e1c1bebfc4be39c446898e8e10b0518"
PINS = {
    "cv_mawps/train.csv": "0674253e6099813cefbb1d6eae3d2dc784ab6ebfdaf8755f6ebb4b99fc1f6ebe",
    "cv_mawps/dev.csv": "bad59cff796b01a87363ea970f1fa80c15f56ff5f4388143aadbdc3feaf5f990",
    "cv_asdiv-a/train.csv": "5c711c9150712141bfde68abf5ee4aecb610563325901320aef41e1e5ecf6c84",
    "cv_asdiv-a/dev.csv": "0813a90f336147b1229a6d1d133c29f7e585cb27cafd651976bb94449a4b81c0",
}
SLOT = re.compile(r"\bnumber([0-9]+)\b")
BINARY = re.compile(r"([-+*/]) number([0-9]+) number([0-9]+)")
MIN_WORDS = 8


def _read(name):
    raw = (ROOT/name).read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Changed role source: {name}")
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True))


def _spans(record):
    """Only read input text. Keep every ASDiv-A prompt, regardless of its arithmetic."""
    text = record["Question"].strip()
    body, question = record["Body"].strip(), record["Ques_Statement"].strip()
    if text.split() != (body+" "+question).split():
        raise ValueError("Inconsistent source boundary")
    projected = role_data.project(SLOT.sub("1", text))
    # A source body can contain no quantities. Its token count still sets
    # a valid prefix, even if the reader's last-sentence estimate differs.
    size = len(re.findall(r"\d+|[^\W\d_]+", SLOT.sub("1", body).casefold()))
    known = projected[0][:size]
    if known and known not in projected:
        projected += (known,)
    return projected


class Rejected(ValueError):
    """A single auditable training-data exclusion reason."""


def _integer(token, width):
    # The source serializes most integers as N.0. Never round fractional
    # strings, accept signs or exponents, or pass through a float.
    match = re.fullmatch(r"([0-9]+)(?:\.0+)?", token)
    if not match or len(match[1]) > width:
        raise Rejected("unsupported_number")
    return int(match[1])


def annotate(record):
    equation = BINARY.fullmatch(record["Equation"].strip())
    if equation is None:
        raise Rejected("not_binary")
    values = tuple(_integer(n, 8) for n in record["Numbers"].split())
    answer = _integer(record["Answer"].strip(), 16)
    text = record["Question"].strip()
    slots = SLOT.findall(text)
    if (not 2 <= len(values) <= 10 or slots != [str(i) for i in range(len(values))]
            or any(c.isdecimal() for c in SLOT.sub("", text))):
        raise Rejected("unbound_literal")
    raw = SLOT.sub(lambda m: str(values[int(m[1])]), text)
    sample = role_data.reader.prepare(raw)
    if not sample or sample[0].values != values:
        raise Rejected("unsupported_input")
    op = "+-*/".index(equation[1])
    i, j = int(equation[2]), int(equation[3])
    if i == j or max(i, j) >= len(values):
        raise Rejected("unbound_operand")
    if op in (0, 2) and i > j:
        i, j = j, i
    choice = op, i, j
    if Program.decode(choice).execute(values, Python) != answer:
        raise Rejected("arithmetic")
    spans = _spans(record)
    if spans[0] != sample[0].words:
        raise ValueError("Unexpected value-dependent tokens")
    return raw, choice, spans


def _unique(records):
    groups, rejected = defaultdict(list), Counter()
    for record in records:
        try:
            raw, choice, spans = annotate(record)
        except Rejected as exc:
            rejected[str(exc)] += 1
            continue
        groups[spans[0]].append((raw, choice, spans))
    unique = []
    conflicts = duplicates = 0
    for rows in groups.values():
        if len({choice for _, choice, _ in rows}) != 1:
            conflicts += len(rows)
            continue
        raw, choice, _ = rows[0]
        # Retain every known boundary even for repeated masked prompts.
        spans = tuple(dict.fromkeys(v for _, _, projections in rows for v in projections))
        unique.append((raw, choice, spans))
        duplicates += len(rows)-1
    return unique, dict(read=len(records), rejected=dict(rejected),
                        eligible=len(records)-sum(rejected.values()), conflicts=conflicts,
                        duplicates=duplicates, unique=len(unique))


def _unit(words):
    """Hide each immediate unit gloss for exclusion only. It may be a verb.

    This deliberately overfilters some unrelated stories. Avoid collapsing
    spans consisting entirely of quantities and their neighboring tokens.
    """
    result = tuple("<unit>" if i and words[i-1] == NUM and w != NUM else w
                   for i, w in enumerate(words))
    return result if any(w not in (NUM, "<unit>") for w in result) else words


def _hits(train, held, divisor):
    reference = {words for spans in held for words in spans}
    postings = defaultdict(list)
    sizes = []
    for words in reference:
        if len(words) < MIN_WORDS:
            continue
        grams = role_data._grams(words)
        for gram in grams:
            postings[gram].append(len(sizes))
        sizes.append(len(grams))
    exact, near = set(), set()
    for i, spans in enumerate(train):
        if any(words in reference for words in spans):
            exact.add(i)
            continue
        for words in spans:
            if len(words) < MIN_WORDS:
                continue
            grams = role_data._grams(words)
            matches = Counter(k for gram in grams for k in postings.get(gram, ()))
            if any(divisor*n >= len(grams)+sizes[k]-n for k, n in matches.items()):
                near.add(i)
                break
    return exact, near


def _families(train, direct):
    """Transitively remove siblings sharing a masked full prompt or statement."""
    postings = defaultdict(list)
    for i, spans in enumerate(train):
        for words in spans:
            postings[words].append(i)
    blocked = set(direct)
    pending = list(direct)
    while pending:
        for words in train[pending.pop()]:
            for i in postings.pop(words, ()):
                if i not in blocked:
                    blocked.add(i)
                    pending.append(i)
    return blocked


def _screen(candidates, populations, strict):
    divisor = 3 if strict else 2
    train = [spans for _, _, spans in candidates]
    neutral = [tuple(map(_unit, spans)) for spans in train]
    direct, plain, counts = set(), set(), {}
    for name, held in populations.items():
        exact, near = _hits(train, held, divisor)
        hits = exact | near
        unit_exact, unit_near = _hits(neutral, [tuple(map(_unit, s)) for s in held], divisor)
        counts[name] = dict(prompts=len(held), exact=len(exact), near_only=len(near),
                            extra_unit_exact=len(unit_exact-hits), extra_unit_near=len(unit_near-hits),
                            short_spans=sum(len(v) < MIN_WORDS for s in held for v in s))
        plain.update(hits)
        direct.update(hits | unit_exact | unit_near)
    blocked = _families([a+b for a, b in zip(train, neutral, strict=True)], direct)
    rows = [(raw, choice) for i, (raw, choice, _) in enumerate(candidates) if i not in blocked]
    return rows, dict(exclusions=counts, threshold=f"1/{divisor}", minimum_fuzzy_words=MIN_WORDS,
                      short_spans=sum(len(v) < MIN_WORDS for s in train for v in s),
                      direct=len(direct), extra_unit=len(direct-plain), siblings=len(blocked-direct),
                      removed=len(blocked), retained=len(rows),
                      operations=dict(Counter("missing" if choice is None else str(choice[0])
                                              for _, choice in rows)),
                      train_sha256=sha256(json.dumps(rows).encode()).hexdigest())


def dataset(strict=True):
    """Return only retained MAWPS training rows and a text-free audit."""
    if type(strict) is not bool:
        raise ValueError("Expected boolean sensitivity setting")
    records = {name: _read(name) for name in PINS}
    candidates, audit = _unique(records["cv_mawps/train.csv"] + records["cv_mawps/dev.csv"])
    source = role_data
    _, count, pin = source.public_chat.PINS["SVAMP"]
    populations = dict(
        svamp=source._held(source.public_chat.DATA/"SVAMP.json", pin, count, "Body", ("Question",), lf=False),
        direction=source._held(source.HERE/"direction_pairs.json", source.DIRECTION, 24,
                               "facts", ("forward", "reverse")),
        blind=source._held(source.HERE/"role_blind.json", source.BLIND, 40, "body", ("a", "b")),
        terminal=[source.project(q) for q, _ in source.terminal_data.single_rows()[1]],
        chains=[source.project(q) for q, _ in source.terminal_data.chain_rows()[1]],
        asdiv=[_spans(r) for r in records["cv_asdiv-a/train.csv"] + records["cv_asdiv-a/dev.csv"]],
    )
    rows, screening = _screen(candidates, populations, strict)
    audit.update(screening, source_sha256=PINS.copy(), revision=REVISION,
                 svamp_sha256=pin, direction_sha256=source.DIRECTION, blind_sha256=source.BLIND)
    return rows, audit


if __name__ == "__main__":
    print(json.dumps([dataset(strict)[1] for strict in (False, True)], sort_keys=True, indent=2))
