"""Offline qualification of an explicit local expression executable.

Expect exact Python and Rust answers for all independently computed cases.
Expect both to reject every negative control. Constant rejection should pass
only the negative controls and the invalid half of each seeded sample.
"""

import json
from pathlib import Path
import random
import subprocess
import sys

if __package__:
    from .formal_expression import evaluate
else:
    from formal_expression import evaluate


BINARY = (Path(__file__).resolve().parent / "rust_executor" / "target" / "release"
          / ("expression.exe" if sys.platform == "win32" else "expression"))
SEEDS = (11, 23, 47)
VALID = (
    ("000000000012\tIs", 12), ("(false)is", False), ("((TRUE))?", True),
    ("1--2++3", 6), ("24 / 2 / 3 * 2 =", 8), ("0 / -7", 0),
    ("-12 / -3", 4), ("3 * -(1 - 4)", 9), ("10-3-2", 5),
    ("not false or false and false", True), ("not (true or false)", False),
    ("1000000000 * 1000000", 10**15), ("-1000000000 * 1000000", -(10**15)),
    ("-" * 255 + "1?", -1), ("not " * 255 + "True", False),
    ("(" * 127 + "42" + ")" * 127 + " is", 42), (" " * 1020 + "1+2?", 3),
)
INVALID = (
    "", " ", "?", "true", "((2))", "1is", "trueis", "2+3?=", "1 is ?", "1=1",
    "1.5 + 1", "1+２", "1+2\x00", "2\x0b+1", "trueorfalse?", "1and 2",
    "1 2 + 3", "(1)(2)?", "2+()", "(1+2", "1-2)", "1**2", "2//2", "1+-",
    "not 1", "+true", "1 and 0", "true or 1", "false and 1/0", "true + false",
    "3/2*2", "-5/2", "0/0", "0000000000001?", "999999999999 * 999999999999",
    "1000000000 * 1000000 + 1 - 1", "-1000000000 * 1000000 - 1 + 1",
    "-" * 256 + "1?", "(" * 128 + "1" + ")" * 128 + "?", " " * 1021 + "1+2?",
    " " * 4096 + "1+2?",
)


def _sample(seed):
    """Use direct arithmetic and truth functions, without a second parser."""
    rng = random.Random(seed)
    rows = []
    for _ in range(200):
        a, b, c = rng.randint(-99999, 99999), rng.randint(1, 999), rng.randint(-999, 999)
        x, y, z = (rng.choice((True, False)) for _ in range(3))
        n = rng.randrange(16)
        prefix = "NoT " * n
        flipped = x != bool(n % 2)
        for question, value in (
            (f"{a} - {b} * -{c} + --{a}", a + b*c + a),
            (f"-(-+{b} + {a}) * ({c} - -{b})", -(a-b)*(c+b)),
            (f"{a*b} / -{b} + --{c}", -a + c),
            (f"{prefix}{x} and {y} OR not NOT {z}", (flipped and y) or z),
            (f"{prefix}({x} or {y}) and not {z}", ((x or y) != bool(n % 2)) and not z),
        ):
            rows.append((question + rng.choice(("", " is", "?", "=", "\tIS")), value))
        for question in (
            f"{a} / ({b} - {b})", f"{b*3+1} / 3 * 3", f"{a} + {x}",
            f"{b} {abs(c)} + 0", f"({a} + {b})({c})?",
        ):
            rows.append((question, None))
    rng.shuffle(rows)
    return rows


def qualify(path: Path, native=None) -> dict:
    """Require each implementation to match the same independent oracle."""
    rows = [*VALID, *((q, None) for q in INVALID)]
    for seed in SEEDS:
        rows.extend(_sample(seed))
    expected = []
    for index, (question, answer) in enumerate(rows):
        if "\r" in question or "\n" in question:
            raise ValueError("Each question must fit on one line")
        target = None if answer is None else str(answer)
        if evaluate(question) != target:
            raise ValueError(f"Python disagrees with control {index} ({question!r})")
        if native is not None and native(question) != target:
            raise ValueError(f"Native library disagrees with control {index}")
        expected.append(("unsupported" if target is None else target).encode("ascii"))

    payload = "".join(q + "\n" for q, _ in rows).encode("utf-8")
    result = subprocess.run(
        [str(path.resolve())], input=payload, capture_output=True, check=True, timeout=10,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    replies = result.stdout.split(b"\n")
    if result.stderr or replies.pop() or len(replies) != len(rows):
        raise ValueError("Expected one LF-terminated response per case and no diagnostics")
    for index, (actual, wanted) in enumerate(zip(replies, expected, strict=True)):
        if actual != wanted:
            raise ValueError(f"Rust disagrees with control {index} ({rows[index][0]!r})")

    rejected = expected.count(b"unsupported")
    return dict(total=len(rows), matched=len(replies), seeds=list(SEEDS),
                cases_per_seed=(len(rows) - len(VALID) - len(INVALID)) // len(SEEDS),
                integer=sum(type(a) is int for _, a in rows),
                boolean=sum(type(a) is bool for _, a in rows),
                unsupported=rejected, always_unsupported_hits=rejected,
                valid_controls=len(VALID), invalid_controls=len(INVALID))


if __name__ == "__main__":
    print(json.dumps(qualify(BINARY), sort_keys=True))
