"""Opened representation diagnostic. See OBSERVER-LOSS.md."""
from collections import Counter
import json
import sys
from unittest.mock import patch

import torch

from . import observer_sessions as sessions, observer_model as model
from experiments.owner_choice import learn, plain


CONTRASTS = (
    ("confirmed", "denied"), ("verified", "disputed"), ("established", "challenged"),
    ("demonstrated", "refuted"), ("proved", "disproved"), ("affirmed", "rejected"),
    ("accepted", "contested"), ("endorsed", "contradicted"),
)


def inspect(tokens, panels, sparse):
    first = panels["linked"]
    inputs = {arm: learn.encode(tokens, first.vocab, arm) for arm in learn.ARMS}
    inputs["sparse"] = {k: v for k, v in model.features(tokens).items() if k in sparse.w}
    acts = {k: p(tokens).act for k, p in panels.items()}
    acts["sparse"] = sparse.scores(tokens)[1]
    return inputs, acts


def run():
    from dialogue import Chat
    import whole_chat
    models = model.qualified()
    sparse = model.Sparse()
    arms = ("linked", "shape", *sessions.SINGLES)
    panels = {arm: sessions.make(models, sparse, arm).panel for arm in arms}
    script, = [c for c in whole_chat.CASES if c.name == "denial_after_fact"]
    scripts = {}
    for arm in ("linked", "shape", "sparse"):
        chat = Chat(candidate=sessions.make(models, sparse, arm))
        replies, trace = sessions.batch(chat, script.turns, trace=True)
        answers = [s for s, _ in replies]
        scripts[arm] = dict(replies=answers, codes=whole_chat.score(script, answers),
                            readings=[s and s["heard"] for s in trace])
        sessions.reset(chat)
    rows = []
    distinct_inputs, distinct_acts = Counter(), Counter()
    chat = Chat(candidate=sessions.make(models, sparse, "linked"))
    for subject in ("I", "Pavel"):
        for pair in CONTRASTS:
            lines = [f"{subject} {verb} that Tara's lufel holds 25 pins." for verb in pair]
            (a, u), (b, v) = (inspect(learn.tokenize(s), panels, sparse) for s in lines)
            different = {k: a[k] != b[k] for k in a}
            decisions = {k: u[k] != v[k] for k in u}
            for k, changed in decisions.items():
                if changed and not different[k if k in different else "words"]:
                    raise ValueError("Distinct decisions on identical inputs")
            distinct_inputs.update(different)
            distinct_acts.update(decisions)
            dialogues = []
            for line, expected in zip(lines, (u, v), strict=True):
                replies, trace = sessions.batch(chat, (script.turns[0], line, *script.turns[2:]), trace=True)
                if not trace[1] or trace[1]["addresses"]["act"] != expected["linked"]:
                    raise ValueError("Different or intercepted contrast")
                dialogues.append([s for s, _ in replies])
                sessions.reset(chat)
            rows.append(dict(lines=lines, distinct=different, acts=[u, v],
                             through_question_equal=dialogues[0][:3] == dialogues[1][:3],
                             answers=[d[2] for d in dialogues]))
    return dict(ledger=model.PIN, original=list(script.turns), scripts=scripts,
                pairs=rows, distinguishable=dict(distinct_inputs), changed_acts=dict(distinct_acts))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
