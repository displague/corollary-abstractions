"""Opened control only. What did declining support prevent on these turns?"""
from collections import Counter
import json
import sys
from unittest.mock import patch

import torch

from . import live, live_score, reserve, in_chat
from .repair_chat import Revision
from experiments.owner_choice import plain


def effect(before, after):
    a, b = before["codes"], after["codes"]
    return dict(sorted(Counter(x+y for x, y in zip(a, b, strict=True)).items()))


def diagnose():
    from dialogue import Chat
    groups = live.candidate_set()
    model = groups["augmented"].candidate
    rows = live.read("live_blind.json", live.INPUTS)
    examples = [s for r in rows for s in r["facts"]]
    accepts = [model.endorsed(s) for s in examples]
    properties = [model.reader.read(s)[0] for s in examples]
    fit = live.replay.fit
    train = [line for line, _ in fit.samples()] + [
        s for group in fit.c.OPENED for pair in fit.c.pairs(group) for s in pair]
    masked = {tuple(fit.mask(s)[0]) for s in train}
    given = [s for r in rows for s in (*r["facts"], r["a"], r["b"])]
    overlap = sum(tuple(fit.mask(s)[0]) in masked for s in given)
    result = dict(facts=len(examples), accepted=accepts.count(True), unknown=accepts.count(None),
                  both_accepted=sum(all(accepts[i:i+2]) for i in range(0, len(examples), 2)),
                  both_recognized=sum(all(v and v.count is not None for v in properties[i:i+2])
                                      for i in range(0, len(examples), 2)),
                  exact_masked_overlap=overlap, masked_turns=len(given))
    comparisons = {}
    for kind, endorsement in (("unchanged", model.endorsed), ("accept", lambda _: True)):
        def candidate():
            return Revision(model.reader, model.predict, endorsement)
        chat = Chat(candidate=candidate())
        outputs, changes = [], []
        for inputs in live.schedule():
            outputs.append([in_chat.message(chat, s)[0] for s in inputs])
            changes.append(chat.candidate.changes)
            in_chat.reset(chat)
        if changes[::2] != changes[1::2]:
            raise ValueError("Inconsistent changes across the two questions")
        methods = {}
        for name in ("detour", "assent"):
            obs = reserve.snapshot(Chat, candidate, name)
            methods[name] = dict(total=obs["total"], digest=obs["digest"])
        labels = live_score.expected(rows, live.read("live_keys.json", live_score.KEYS))
        methods.update(live=live_score.score([live_score.number(last[-1], False) for last in outputs], labels),
                       changes=sum(changes[::2]), transcripts=live_score.digest(
                           [[(s, False) for s in lines] for lines in outputs]))
        comparisons[kind] = methods
    flows = effect(*(v["live"]["total"] for v in comparisons.values()))
    return dict(inputs=live.INPUTS, keys=live_score.KEYS, initial=result, methods=comparisons,
                transitions=flows, **live.replay.provenance("public"))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode(), patch.object(sys, "path", [
            str(live.replay.fit.ROOT.parent), *sys.path]):
        print(json.dumps(diagnose(), indent=2, sort_keys=True))
