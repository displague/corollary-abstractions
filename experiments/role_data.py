"""Training-only split for ROLE-LINKS.md. Holdouts can only remove rows.

Before checking sources, predict 7,204 candidate rows, no conflicting
programs for an identical masked prompt and fewer than 10% removed.
The threshold is inclusive even for short statements. A match removes
every training question sharing the same nonempty masked statement.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
with patch.object(sys, "path", [str(HERE), *sys.path]):
    import public_chat
    from quantity_literals import parse
    import requested_program as reader
    import role_worlds
    import terminal_data
    import train_requested


BLIND = "858dd9271c80c024aee6f2b11f50824e1c716bb1fb720c6edc02af2d20e9b475"
DIRECTION = "739e58680b6417287725ba0befe6c2e3f0d4fdfe8a943b4ed43b51c5dd048732"


def project(raw, body=None):
    """Keep masked words only. A known body may differ from the inferred prefix."""
    sample = reader.prepare(raw)
    if sample is None:
        raise ValueError("Unsupported split input")
    text, start = sample
    prefix = text.words[:start]
    variants = [text.words]
    if prefix:
        variants.append(prefix)
    if body is not None:
        facts = parse(body)
        if facts is None or text.words[:len(facts.words)] != facts.words:
            raise ValueError("Invalid source boundary")
        if facts.words != prefix:
            variants.append(facts.words)
    return tuple(variants)


def _held(path, pin, count, body_field, questions, *, lf=True):
    raw = path.read_bytes()
    if lf:
        raw = raw.replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Changed exclusion file: {path.name}")
    records = json.loads(raw)
    if len(records) != count:
        raise ValueError("Changed exclusion roster")
    prompts = []
    for record in records:
        body = record[body_field].strip()
        for field in questions:
            prompts.append(project(body + " " + record[field].strip(), body))
    return prompts


def _grams(words):
    return set(zip(words, words[1:], words[2:]))


def overlaps(train, held):
    """As in question_families.similarities, including spans of 3–7 words.

    Compare full prompts and both body projections, also across boundaries.
    Return training positions only. Exact matches include short spans.
    """
    reference = {words for variants in held for words in variants}
    postings = defaultdict(list)
    sizes = []
    for i, words in enumerate(reference):
        grams = _grams(words)
        sizes.append(len(grams))
        for gram in grams:
            postings[gram].append(i)
    exact, near = set(), set()
    for index, variants in enumerate(train):
        if any(words in reference for words in variants):
            exact.add(index)
            continue
        for words in variants:
            grams = _grams(words)
            counts = Counter(i for gram in grams for i in postings.get(gram, ()))
            if any(2 * n >= len(grams) + sizes[i] - n for i, n in counts.items()):
                near.add(index)
                break
    return exact, near


def filter_rows(sources, held):
    """Keep source and scene order. Missing is an explicit label, never a wildcard."""
    rows, origins, projections, groups = [], [], [], []
    labels = {}
    for source, (examples, width) in sources.items():
        if len(examples) % width:
            raise ValueError("Partial training scene")
        start = len(groups)
        for raw, label in examples:
            spans = project(raw)
            full = spans[0]
            if labels.setdefault(full, label) != label:
                raise ValueError("Conflicting masked training labels")
            groups.append(spans[1] if len(spans) > 1 else full)
            projections.append(spans)
            rows.append((raw, label))
            origins.append(source)
        for i in range(start, len(groups), width):
            if len(set(groups[i:i+width])) != 1:
                raise ValueError("Inconsistent training scene boundaries")

    matches, direct = {}, set()
    for name, population in held.items():
        exact, near = overlaps(projections, population)
        matches[name] = dict(prompts=len(population), exact=len(exact), near_only=len(near))
        direct.update(exact | near)
    blocked = {groups[i] for i in direct}
    keep = [i for i, group in enumerate(groups) if group not in blocked]
    retained = [rows[i] for i in keep]
    hits = Counter(origins[i] for i in direct)
    kept = Counter(origins[i] for i in keep)
    by_source = {source: dict(before=len(data), direct=hits[source], kept=kept[source],
                              removed=len(data)-kept[source])
                 for source, (data, _) in sources.items()}
    return retained, dict(before=len(rows), retained=len(keep), removed=len(rows)-len(keep),
                          direct=len(direct), blocked_families=len(blocked), conflicts=0,
                          sources=by_source, exclusions=matches,
                          operations=dict(Counter("missing" if p is None else str(p[0])
                                                  for _, p in retained)),
                          train_sha256=sha256(json.dumps(retained).encode()).hexdigest())


def dataset():
    previous, singles, held, info = train_requested.dataset()
    generated = previous[:info["generated"]]
    if previous[len(generated):] != singles:
        raise ValueError("Unexpected training source order")
    _, count, pin = public_chat.PINS["SVAMP"]
    populations = dict(
        svamp=_held(public_chat.DATA/"SVAMP.json", pin, count, "Body", ("Question",), lf=False),
        direction=_held(HERE/"direction_pairs.json", DIRECTION, 24, "facts", ("forward", "reverse")),
        blind=_held(HERE/"role_blind.json", BLIND, 40, "body", ("a", "b")),
        terminal=[project(q) for q, _ in held],
        chains=[project(q) for q, _ in terminal_data.chain_rows()[1]],
    )
    rows, audit = filter_rows(dict(original=(generated, 3), terminal=(singles, 1),
                                   roles=(role_worlds.rows(), 4)), populations)
    audit.update(previous_sha256=info["train_sha256"], svamp_sha256=pin,
                 blind_sha256=BLIND, direction_sha256=DIRECTION)
    return rows, audit


if __name__ == "__main__":
    print(json.dumps(dataset()[1], sort_keys=True, indent=2))
