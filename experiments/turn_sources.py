"""Recover two-turn training cases from the pinned strict MAWPS screen.

Before measuring, predict 340 of 461 retained prompts have two quantities
in Body and none in Ques_Statement, and the punctuation estimate differs
from the supplied split in at least 20 such cases. Check for ambiguous
splits among masked duplicates. Count identical facts that lead to
different programs when the question is hidden.

Only the text-free audit is suitable for publication.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import re

if __package__:
    from . import role_mawps as mawps
    from .event_roles import tokens
    from .operation_program import Op
    from .quantity_literals import parse
else:
    import role_mawps as mawps
    from event_roles import tokens
    from operation_program import Op
    from quantity_literals import parse


# The "third" source digest in fit_role_sources.py, before resampling.
STRICT = "d2cd345799a158dd09dfe80a71378295401f0585bfdada185a25fd54b72198f6"


def _digest(rows):
    return sha256(json.dumps(rows).encode()).hexdigest()


def _recover(strict, records, *, arities=(2,)):
    """Join on the full screened prompt. A punctuation prefix is never a split key."""
    matches = defaultdict(list)
    for record in records:
        try:
            raw, choice, spans = mawps.annotate(record)
        except mawps.Rejected:
            continue
        # annotate has checked ordered slot binding, exact execution and
        # that joining these two fields reconstructs the input words.
        values = parse(raw).values
        source, query = (mawps.SLOT.sub(lambda m: str(values[int(m[1])]), record[field].strip())
                         for field in ("Body", "Ques_Statement"))
        if raw.split() != (source+" "+query).split():
            raise ValueError("Changed source partition")
        matches[spans[0]].append((raw, choice, source, query))

    rows, seen = [], set()
    prefixes = defaultdict(Counter)
    excluded = Counter()
    duplicates = disagreed = surface_only = fallback = 0
    for raw, choice in strict:
        text, guess = mawps.role_data.reader.prepare(raw)
        group = matches.get(text.words)
        if (not group or group[0][:2] != (raw, choice) or text.words in seen
                or any(item[1] != choice for item in group)):
            raise ValueError("Inconsistent screened representative")
        seen.add(text.words)
        duplicates += len(group)-1
        # Same masked prompt with competing authentic splits cannot teach a
        # unique boundary. Discard the group even if one split would qualify.
        lengths = [len(tokens(source)) for _, _, source, _ in group]
        if not all(lengths):
            # If a body exceeds the reader's limits use whitespace on both
            # sides of the comparison. Report this fallback separately.
            fallback += 1
            lengths = [len(source.split()) for _, _, source, _ in group]
        masked = {len(re.findall(r"\d+|[^\W\d_]+", source.casefold())) for _, _, source, _ in group}
        if len(set(lengths)) != 1 or len(masked) != 1:
            surface_only += len(masked) == 1
            excluded["ambiguous_boundary"] += 1
            continue
        _, _, source, query = group[0]
        body = parse(source)
        if len(text.values) not in arities:
            excluded["wrong_arity"] += 1
            continue
        if not body or body.values != text.values:
            excluded["amount_in_query"] += 1
            continue
        if text.words[:len(body.words)] != body.words:
            raise ValueError("Changed source prefix")
        if len(body.words) == len(text.words):
            excluded["empty_request"] += 1
            continue
        disagreed += guess != len(body.words)
        prefixes[body.words][choice] += 1
        rows.append((source, query, choice))

    conflicts = [counts for counts in prefixes.values() if len(counts) > 1]
    operations = Counter(f"{Op(op).name.lower()}_{i}{j}" for _, _, (op, i, j) in rows)
    counts = dict(strict=len(strict), strict_sha256=_digest(strict), retained=len(rows),
                  surface_only_conflicts=surface_only, whitespace_fallbacks=fallback,
                  masked_duplicates=duplicates, excluded=dict(excluded), operations=dict(operations),
                  punctuation_disagrees=disagreed, unique_prefixes=len(prefixes),
                  prefix_conflicts=len(conflicts), conflicting_rows=sum(c.total() for c in conflicts),
                  hidden_min_errors=sum(c.total()-max(c.values()) for c in conflicts),
                  train_sha256=_digest(rows))
    return rows, counts


def dataset(*, arities=(2,)):
    """Return screened (body, request, program) rows in their original order."""
    strict, audit = mawps.dataset(strict=True)
    if audit["train_sha256"] != STRICT or _digest(strict) != STRICT:
        raise ValueError("Changed strict MAWPS screen")
    records = mawps._read("cv_mawps/train.csv")+mawps._read("cv_mawps/dev.csv")
    return _recover(strict, records, arities=arities)


if __name__ == "__main__":
    print(json.dumps(dataset()[1], indent=2, sort_keys=True))
