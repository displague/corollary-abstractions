"""ADR 0163. Balanced triples with input-only workers and independent labels."""
import re

import assignment_scores as assignments
import system_cases as cases

INPUT = "e9ae36064f6fea160fd4401f3d6c20d461f56aaf01efb8381be10de8bdd732d9"
LABELS = "5320cddc4d680b7301dc642ef07a6cc3aa396566714a50dff9d665f491ec332e"
SEALS = "2f948e6e3ee6f893799c0abe934c6d9de8224f79af6ecafe6334824171f3f774"
FREEZE = assignments.FREEZE


def signature(text, people):
    """Order of mentions and the possible shortcut before each person."""
    words = re.findall(r"\d+|[^\W\d_]+", text.casefold())
    cues = []
    for i, word in enumerate(words):
        if word in people:
            prior = words[i-1] if i else ""
            cues.append((word, prior if prior in ("to", "for", "upon") else None))
        elif word.isdecimal():
            cues.append(int(word))
    if len(cues) != 4 or any(words.count(name) != 1 for name in people):
        raise ValueError("Need exactly two people and two amounts")
    return tuple(cues)


def order(lines, keys):
    if len(lines) != 36 or len(keys) != 36:
        raise ValueError("Incomplete matched-cue schedule")
    pairs, unknown = [], []
    for i in range(0, 36, 3):
        group = range(i, i+3)
        yes = [j for j in group if keys[j]["owners"]]
        if len(yes) != 2:
            raise ValueError("Need two assignments and one unresolved case")
        names = set(keys[yes[0]]["owners"])
        if (len({signature(lines[j][1], names) for j in group}) != 1
                or len({(lines[j][0], lines[j][2]) for j in group}) != 1
                or any(len({keys[j][k] for j in group}) != 1
                       for k in ("target", "source", "unit", "out", "per"))):
            raise ValueError(f"Changed cue or context at triple {i//3+1}")
        pairs.extend(yes)
        unknown.extend(j for j in group if j not in yes)
    indices = pairs + unknown
    assignments.validate(reorder(lines, indices), reorder(keys, indices), unknowns=12)
    return indices


def reorder(rows, indices):
    return [rows[i] for i in indices]


def load():
    if assignments.frozen() != FREEZE:
        raise ValueError("Changed assignment reader")
    lines = cases.pinned(cases.HERE/"balanced_inputs.json", INPUT)
    keys = cases.pinned(cases.HERE/"balanced_keys.json", LABELS)
    order(lines, keys)
    return lines, keys, cases.pinned(cases.HERE/"balanced_seals.json", SEALS)


def score(lines, replies, states, keys):
    indices = order(lines, keys)
    result = assignments.score(*(reorder(rows, indices) for rows in (lines, replies, states, keys)))
    complete, verified = [], []
    for i in range(12):
        if result["unit_hits"][2*i:2*i+2] == "++" and result["unknown"][i] == ".":
            complete.append(i+1)
            if ({2*i+1, 2*i+2}.issubset(result["verified"])
                    and 25+i not in result["unsupported_histories"]):
                verified.append(i+1)
    result.update(complete=complete, strict=verified, original_rows=[i+1 for i in indices],
                  seal=cases.suite.digest(list(zip(replies, states, strict=True))))
    return result
