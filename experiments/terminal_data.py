"""Weak terminal programs from the pinned GSM8K main training split.

Before measuring, expect 80 to 700 distinct usable single-operation groups,
fewer than ADR 0085's first-step labels. Predict clean two-step chains
outnumber single operations, at least one of the four operations has fewer
than 25 training examples, and no masked SVAMP overlaps survive exclusion.

Only six singles survived, refuting the range. The follow-up prediction
of fewer than 200 raw one-marker solutions also failed (404). Before
splitting the accepted chains, expect over 350 two-step training groups
and fewer reverse divisions than reverse subtractions at the final step.

Only marker arithmetic, the final integer and unambiguous mention addresses
are checked. These checks do not establish that prose correctly describes
the arithmetic. Never publish source rows or use SVAMP labels for fitting.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

import operation_data
from operation_program import INVALID, Python
import public_chat
from quantity_literals import parse
import word_problem_coverage as corpus


# Operands follow the executor's bounds. Grouped thousands are allowed in
# the final answer, only with intact three-digit groups.
STEP = re.compile(r"<<[ \t]*([0-9]{1,8})[ \t]*([+*/-])[ \t]*([0-9]{1,8})"
                  r"[ \t]*=[ \t]*(-?[0-9]{1,16})[ \t]*>>")
FINAL = re.compile(r"####[ \t]+(-?(?:[0-9]{1,16}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,5}))")


class Unsupported(ValueError):
    """One mutually exclusive audit reason per rejected training row."""


def calculations(solution):
    work, _, end = solution.rstrip().rpartition("\n")
    final = FINAL.fullmatch(end)
    if not final or "####" in work:
        raise Unsupported("final_format")
    remainder = STEP.sub("", work)
    if "<" in remainder or ">" in remainder:
        raise Unsupported("unsupported_marker")
    steps = []
    for x, symbol, y, total in STEP.findall(work):
        op, a, b = "+-*/".index(symbol), int(x), int(y)
        result = Python.calculate(op, a, b)
        if result == INVALID or result != int(total):
            raise Unsupported("invalid_arithmetic")
        steps.append((op, a, b, result))
    if not steps:
        raise Unsupported("missing_marker")
    if steps[-1][3] != int(final[1].replace(",", "")):
        raise Unsupported("wrong_terminal")
    if len(steps) > 2:
        raise Unsupported("more_than_two")
    return steps


def _address(values, x):
    if x not in values:
        raise Unsupported("unbound_operand")
    if values.count(x) != 1:
        raise Unsupported("ambiguous_operand")
    return values.index(x)


def annotation(question, solution):
    """Verify a complete chain. The first result occupies the next free slot."""
    steps = calculations(solution)
    text = parse(question)
    if not text:
        raise Unsupported("unsupported_question")
    values = text.values
    chain = []
    for op, a, b, result in steps:
        i, j = _address(values, a), _address(values, b)
        if i == j:
            raise Unsupported("repeated_operand")
        if chain:
            if len(text.values) not in (i, j):
                raise Unsupported("unlinked_second")
            if set(chain[0][1:]).intersection((i, j)):
                raise Unsupported("reused_mention")
        if op in (0, 2):
            i, j = sorted((i, j))
        chain.append((op, i, j))
        values += (result,)
    return text, tuple(chain)


def svamp_words():
    """Project the pinned public questions to masked exclusion keys only."""
    _, expected, pin = public_chat.PINS["SVAMP"]
    raw = (public_chat.DATA / "SVAMP.json").read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Changed SVAMP source")
    rows = json.loads(raw)
    if len(rows) != expected:
        raise ValueError("Changed SVAMP size")
    words = set()
    for row in rows:
        question = row["Body"].strip() + " " + row["Question"].strip()
        if not question.strip():
            raise ValueError("Empty SVAMP question")
        text = parse(question)
        if text:
            words.add(text.words)
    return words


def _signature(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def _summary(rows, steps):
    summary = dict(total=len(rows), sha256=_signature(rows))
    if steps == 2:
        summary["groups_sha256"] = _signature([parse(q).words for q, _ in rows])
    labels = [chain if steps == 2 else (chain,) for _, chain in rows]
    for key, operations in (("operations", range(4)), ("reverse", (1, 3))):
        counts = []
        for i in range(steps):
            active = [row[i] for row in labels if key == "operations" or row[i][1] > row[i][2]]
            counts.append([sum(p[0] == k for p in active) for k in operations])
        summary[key] = counts if steps == 2 else counts[0]
    return summary


def partition(pairs, excluded, *, steps=1):
    """One source-order representative per unambiguous masked question."""
    if steps not in (1, 2):
        raise ValueError("Expected one or two steps")
    groups = defaultdict(dict)
    rejected = Counter()
    raw_markers, one_marker_rejections = Counter(), Counter()
    read = single = two_step = 0
    for question, solution in pairs:
        read += 1
        markers = solution.count("<<")
        raw_markers[str(markers) if markers < 3 else "3+"] += 1
        try:
            text, chain = annotation(question, solution)
        except Unsupported as exc:
            rejected[str(exc)] += 1
            if markers == 1:
                one_marker_rejections[str(exc)] += 1
            continue
        single += len(chain) == 1
        two_step += len(chain) == 2
        groups[text.words].setdefault(chain, question)
    train, held = [], []
    conflicts = overlap = single_groups = two_step_groups = 0
    for words, choices in sorted(groups.items()):
        if len(choices) != 1:
            conflicts += 1
            continue
        if words in excluded:
            overlap += 1
            continue
        (chain, question), = choices.items()
        single_groups += len(chain) == 1
        two_step_groups += len(chain) == 2
        if len(chain) != steps:
            continue
        # Same masked split as operation_data.partition, independent of values.
        bucket = int.from_bytes(sha256(" ".join(words).encode()).digest(), "big") % 5
        (train if bucket else held).append((question, chain[0] if steps == 1 else chain))
    stats = dict(read=read, single=single, two_step=two_step, rejected=dict(rejected),
                 raw_markers=dict(raw_markers), one_marker_rejections=dict(one_marker_rejections),
                 groups=len(groups), conflicts=conflicts, overlap=overlap,
                 single_groups=single_groups, two_step_groups=two_step_groups,
                 train=_summary(train, steps), held=_summary(held, steps))
    return train, held, stats


def _rows(steps):
    excluded = svamp_words()
    train, held, stats = partition(operation_data.source(), excluded, steps=steps)
    registry = json.loads((corpus.SOURCES / "manifest.json").read_bytes())
    gsm = next(s for s in registry["sources"] if s["id"] == corpus.GSM)
    pin, = (f for f in gsm["files"] if f["filename"].startswith("main/train-"))
    stats.update(gsm_revision=gsm["hf_revision"], gsm_train_sha256=pin["sha256"],
                 svamp_sha256=public_chat.PINS["SVAMP"][2], svamp_exclusion_keys=len(excluded))
    return train, held, stats


def single_rows():
    """Return (training rows, held rows, aggregate audit) with both sources pinned."""
    return _rows(1)


def chain_rows():
    """Return the same split for (question, (first, second)) rows.

    Append the first result to the raw mentions before binding the second
    operation. A reverse second step means the previous result is on the left.
    """
    return _rows(2)


if __name__ == "__main__":
    print(json.dumps({"single": single_rows()[2], "chain": chain_rows()[2]},
                     indent=2, sort_keys=True))
