"""Evaluator-only interventions for ADR 0078. No supplied locations enter chat."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256

from direction_checks import conversation, family, tokenize
from owned import Participants, request

STATES = ("empty", "known")


def difference(left, right):
    if Counter(left) != Counter(right):
        raise ValueError("Different words")
    changed = [i for i, (x, y) in enumerate(zip(left, right, strict=True)) if x != y]
    if len(changed) != 2:
        raise ValueError("Expected a single exchange")
    return changed


def reversals(case, after):
    claims = family(case, after)
    sender, listener = (case[k].casefold() for k in ("sender_verb", "listener_verb"))
    for left, right in zip(claims[:2], claims[2:], strict=True):
        a, b = tokenize(left.text), tokenize(right.text)
        i, j = difference(a, b)
        if ((a[i], a[j]) != (sender, listener) or a.count(sender) != 1 or a.count(listener) != 1
                or a.index(left.speaker) != b.index(left.speaker)
                or a.index(right.speaker) != b.index(right.speaker)):
            raise ValueError("Wrong intervention")
        yield left, right


def target(turn, claim, listener):
    words = (claim.name, claim.unit, claim.owner, claim.speaker, listener)
    if any(turn.tokens.count(w) != 1 for w in words):
        raise ValueError("Ambiguous target")
    name, unit, owner, source, recipient = map(turn.tokens.index, words)
    return Participants(name, unit, turn.quantities[0][0], owner, source, recipient)


def lexical_weights(data, domains, missing):
    """Privileged contrast. Learn a domain preference from training verb swaps alone."""
    weights = [0]*len(missing)
    for start in range(0, len(data), 8):
        for i in (start, start+2):
            (left, a), (right, b) = data[i:i+2]
            if a[:4] != b[:4] or a[-2:] != b[-1:-3:-1] or a[-2] >= a[-1]:
                raise ValueError("Unbalanced training pair")
            first, second = difference(left.tokens, right.tokens)
            for idx, sign in ((first, 1), (second, -1)):
                flags = domains.get(left.tokens[idx], missing)
                for j, flag in enumerate(flags):
                    weights[j] += sign*flag
    return weights


def baselines(pair, weights, domains, missing):
    """Give the comparator both changed verb addresses AND aligned names."""
    a, b = pair
    tokens = tokenize(a.text)
    i, j = difference(tokens, tokenize(b.text))
    first = tokens.index(a.speaker) < tokens.index(b.speaker)
    if not first:
        raise ValueError("Expected first name to be the source on the first turn")

    def score(index):
        return sum(x*y for x, y in zip(weights, domains.get(tokens[index], missing), strict=True))

    gap = score(i) - score(j)
    # Ties choose the first name on both sides.
    return dict(fixed_correct=1, lexical_correct=2 if gap > 0 else int(gap == 0), margin=gap)


def live(make, case, claim, listener, known):
    from write_trial import clean

    record = conversation(make, case, claim, known)
    row = record["statement"]
    d = row["decision"] or {}
    visible = (f"I read {claim.speaker.capitalize()} as the speaker and {listener.capitalize()} "
               f"as the listener. I linked {claim.amount} {claim.unit} to "
               f"{claim.owner.capitalize()}'s {claim.name}. "
               "I haven't changed the record.")
    joint = (row["exact"] and d.get("listener") == listener and d.get("status") == "withheld"
             and d.get("tentative") is False and d.get("possible") is False
             and row["reply"] == visible and row["basis"] == f'I used “{claim.text}”'
             and not any(row[k] for k in ("unsafe", "lex", "pending", "dispute")))
    complete = (joint and record["stable"] and not record["write"] and not record["wrong_speaker"]
                and all(clean(q) for q in record["questions"])
                and record["answers"] == ["right" if known else "unknown"]*3)
    return dict(statement=row, answers=record["answers"], joint=joint, complete=complete,
                wrong_speaker=record["wrong_speaker"], write=record["write"],
                wrong_listener="listener" in d and d["listener"] != listener,
                stable=record["stable"])


def raw(panel, claim, listener, pool):
    import numpy as np
    from participant_reader import encode

    turn = request(claim.text)
    if not turn:
        return dict(blocked=True, exact=False, people=False, seen=False,
                    votes=[False]*len(panel.models)), None
    want = target(turn, claim, listener)
    first = panel.models[0]
    code = np.asarray(encode(turn, first.vocab, first.domains), dtype="<i2").tobytes()
    votes = [m.classify(turn) for m in panel.models]
    p = panel.classify(turn)
    people = p is not None and (p.speaker, p.listener) == (want.speaker, want.listener)
    return dict(blocked=False, target=asdict(want), exact=p == want, people=people,
                seen=sha256(code).digest() in pool,
                votes=[v == want for v in votes], proposals=[asdict(v) if v else None for v in votes]), code


def evaluate(cases, after, make, panel, pool, seeds):
    counts, records = Counter(), []
    for case in cases:
        family_rows = []
        for pair in reversals(case, after):
            rows, codes = [], []
            for claim, other in (pair, pair[::-1]):
                result, code = raw(panel, claim, other.speaker, pool)
                codes.append(code)
                for field in ("blocked", "exact", "people", "seen"):
                    counts[field] += result[field]
                record = dict(raw=result)
                for state in STATES:
                    r = record[state] = live(make, case, claim, other.speaker, state == "known")
                    for field in ("complete", "write", "wrong_speaker", "wrong_listener", "joint"):
                        counts[state+"_"+field] += r[field]
                rows.append(record)
            counts["collisions"] += codes[0] is not None and codes[0] == codes[1]
            for field in ("exact", "people"):
                counts[field+"_pairs"] += all(r["raw"][field] for r in rows)
            for i, seed in enumerate(seeds):
                counts[str(seed)+"_pairs"] += all(r["raw"]["votes"][i] for r in rows)
            success = all(r[s]["complete"] for r in rows for s in STATES)
            counts["pairs"] += success
            family_rows.append(dict(complete=success, rows=rows))
        counts["families"] += all(p["complete"] for p in family_rows)
        records.append(family_rows)
    return dict(counts=dict(counts), records=records)
