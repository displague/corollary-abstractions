"""Reproduce the opened ordered reader before comparing program implementations.

Expect the same public reply hash, six earlier session digests and 96 strict
writer-seven marks. For the new comparison include every path and decision,
even when the numerical score stays unchanged. Omit only elapsed time.
"""
from fractions import Fraction
from hashlib import sha256
import json

import asking_reader
import asking_replay as replay
import asking_score


LEARNED = "ea33116ee463801c7265787678c997a39adb3bf9d7f44beec74699129ae38ff5"
GRADE = "8a6b813cf4e7cccf0f877cb36a47dd5910d2b6d936098cf807db183a4b660cf8"


def policy():
    full = replay.reader.compose()[0]["full"]
    return asking_reader.compose(full)[0]["ordered"]


def instance(policy):
    chat = replay.chat.factory(policy)
    chat._load()
    chat.problems._models()
    if chat.reader != "loaded" or chat.problems.status != "loaded":
        raise ValueError("Missing readers")
    chat.reply(replay.SUITE.QUESTION)
    return chat


def histories(instance, groups):
    """Reset before each history. Keep evaluation metadata out of Chat."""
    return {name: replay.sessions(instance, lines) for name, lines, _ in groups}


def _ordered(filename, pin):
    text = (replay.ROOT/filename).read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != pin:
        raise ValueError(f"Changed reference {filename}")
    return json.loads(text)["methods"]["ordered"]


def verify(groups, runs):
    """Check prior receipts and return stronger hashes for comparing two replays."""
    learned = _ordered("asking_learned.json", LEARNED)
    grade = _ordered("asking_grade.json", GRADE)
    names = [name for name, _, _ in groups]
    if (len(names) != len(runs) or set(names) != set(runs)
            or set(runs) != {*learned["writers"], "seven", "public"}):
        raise ValueError("Missing or repeated group")
    digests = {}
    for name, histories, keys in groups:
        rows = runs[name]
        for row, lines, _ in zip(rows, histories, keys, strict=True):
            if (row["input"] != replay.public.history.digest(lines)
                    or any(len(row[k]) != len(lines) for k in ("replies", "traces", "decisions", "paths"))):
                raise ValueError(f"Incomplete or misaligned session in {name}")
        if name == "public":
            split = replay.public.score(rows, histories, [y["value"] for y in keys])
            if split["answers"] != learned["split"]["answers"]:
                raise ValueError("Changed split replies")
        elif name == "seven":
            # Each prefix contributes just its last reply, in the original turn order.
            values = [replay.public.public.extract(row["replies"][-1]) for row in rows]
            strict = [v if type(v) is Fraction else None for v in values]
            if len(strict) != 96 or asking_score.marks(keys, strict)["codes"] != grade["strict"]["codes"]:
                raise ValueError("Changed strict marks for writer seven")
        else:
            # binding_gate.writers did not capture paths and replaced the clock with null.
            prior = [dict({k: v for k, v in row.items() if k != "paths"}, ns=None) for row in rows]
            if replay.ROLE._digest(prior) != learned["writers"][name]["digest"]:
                raise ValueError(f"Changed evidence for writer {name}")
        digests[name] = replay.ROLE._digest([{k: v for k, v in row.items() if k != "ns"} for row in rows])
    return digests
