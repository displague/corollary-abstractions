"""Post-score label interventions. Never imported by a candidate or a blind run."""
from collections import Counter
from copy import copy
from dataclasses import replace
from itertools import permutations
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import counted_panels, items_audit, items_reference as test, items_score, items_sessions
from . import live, live_score, observer_sessions, verbs_score, verbs_sessions


FACTORS = ("opening", "nouns", "review", "question")


def attribution(cells):
    """Distribute interactions evenly over all orders of reading repairs."""
    totals = Counter()
    orders = list(permutations(range(len(FACTORS))))
    for order in orders:
        mask = 0
        for bit in order:
            before = mask
            mask |= 1 << bit
            totals[FACTORS[bit]] += cells[mask] - cells[before]
    if sum(totals.values()) != len(orders)*(cells[-1]-cells[0]):
        raise ValueError("Incomplete decomposition")
    return {name: round(value/len(orders), 3) for name, value in totals.items()}


def reading(tokens, fact, kind):
    lower = [t.casefold() for t in tokens]
    pos = [lower.index(fact[role])+1 for role in items_audit.ROLES]
    n, = [j for j, t in enumerate(tokens, 1) if t.isdecimal()]
    return counted_panels.Roles(kind, *pos, n)


def replay(factory, prompts, keys, labels, fixes):
    from dialogue import Chat
    c = factory()
    chat = Chat(candidate=c)
    observer_sessions.prepare(chat)
    c.sparse = copy(c.sparse)
    c.dictionary = copy(c.dictionary)
    sessions, traces = [], []
    used = Counter()
    for i, (lines, label) in enumerate(zip(prompts, labels, strict=True)):
        key = keys[i//8]
        kind = key["kind"]
        turns = [learn.tokenize(s) for s in lines]
        calls = []

        def frame(tokens):
            step = len(calls)
            if step >= 3 or tokens != turns[step]:
                raise ValueError("Unexpected numeric input")
            calls.append(step)
            f = factory.joint.panel(tokens)
            if step < 2 and "opening" in fixes:
                used["opening"] += 1
                return replace(f, act=kind, mine=0, theirs=0)
            if step == 2 and "review" in fixes:
                used["review"] += 1
                return replace(f, act="review_"+kind, mine=label["mine"], theirs=label["theirs"])
            return f

        def nouns(tokens):
            step = calls[-1]
            if "nouns" in fixes and step < 2:
                used["nouns"] += 1
                return reading(tokens, key["facts"][step], kind)
            return factory.panel(tokens)

        def question(tokens):
            if tokens != turns[-1]:
                raise ValueError("Unexpected question input")
            used["question"] += 1
            return "ask_"+kind, None

        def sign(word, method):
            index = used["signs"] % 2
            if word != turns[2][label[("mine", "theirs")[index]]-1].casefold():
                raise ValueError("Unexpected judgment address")
            used["signs"] += 1
            return 1 if label[("user", "other")[index]] else -1

        c.reader, c.counted = frame, nouns
        if "question" in fixes:
            c.sparse.scores = question
        if "signs" in fixes:
            c.dictionary.score = sign
        replies, events = verbs_sessions.trace(chat, lines)
        if len(calls) != 3:
            raise ValueError("Skipped numeric turn")
        sessions.append(dict(replies=replies))
        traces.append(events)
    return sessions, traces, dict(used)


def run():
    saved = json.loads((verbs_score.verbs.model.fit.ROOT/"items_fresh.json").read_bytes())
    if (saved["inputs"] != test.INPUTS or saved["keys"] != items_score.KEYS
            or saved["review"] != items_score.READINGS or not saved["review"]):
        raise ValueError("Expected complete reviewed study")
    keys = live.read("items_keys.json", items_score.KEYS)
    rows, prompts = test.rows(), test.schedule()
    labels = verbs_score.expected(rows, keys)
    factory = items_sessions.Factory()
    counts, results = [], {}
    for mask in range(17):
        fixes = [k for i, k in enumerate(FACTORS) if mask & (1 << i)]
        if mask == 16:
            fixes = [*FACTORS, "signs"]
        sessions, traces, used = replay(factory, prompts, keys, labels, fixes)
        raw = [s["replies"] for s in sessions]
        if mask == 0 and (live_score.digest(raw) != saved["methods"]["items"]["transcripts"]
                          or live_score.digest(traces) != saved["audit"]["items"]["digest"]):
            raise ValueError("Changed untouched path")
        scores = verbs_score.measure([live_score.number(*s[-1]) for s in raw], labels)
        counts.append(scores["right"])
        audit = items_audit.trace(rows, keys, labels, traces, sessions)
        results["+".join(fixes) or "natural"] = dict(scores=scores, bindings=audit, supplied=used)
    return dict(cells=results, mean_marginal_answers=attribution(counts[:16]), inputs=test.INPUTS,
                keys=items_score.KEYS, digest=saved["digest"])


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
