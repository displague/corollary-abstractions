"""Opened intervention only. Preserve both user turns and the actual first reply."""
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_followup as second
from event_followup import evaluate, trial
from event_capture import chat, capture, old, plain
from event_replay import ROLE, ROOT


def change(reader, lines, keep):
    scene, question = lines
    reader.reply("reset")
    if not trial.loss.whole_chat.cleared(reader) or reader.local or reader.scale.assist:
        raise ValueError("Expected clean Chat")
    first = reader.reply(scene)
    pending = reader.candidate.unanswered == scene
    present = bool(reader.recent and reader.recent[-1][0] == scene)
    if keep and present:
        reader.candidate.unanswered = scene
    final = reader.reply(question)
    return dict(first=first, pending=pending, present=present, answer=final,
                link=getattr(reader.candidate, "link", None), trace=reader.candidate.trace, basis=reader.basis)


def measure(method, pairs, expected, prior):
    reader = chat.factory(method)
    original = [change(reader, lines, False) for lines in pairs]
    modified = [change(reader, lines, True) for lines in pairs]
    available, gained, changed, linked = [], [], [], []
    for i, (before, after) in enumerate(zip(original, modified, strict=True), 1):
        if any(before[k] != after[k] for k in ("first", "present", "pending")):
            raise ValueError("First turn changed")
        if before["pending"]:
            available.append(i)
        elif before["present"]:
            gained.append(i)
        if before != after:
            if i not in gained:
                raise ValueError("Changed without an intervention")
            changed.append(i)
        if after["link"]:
            linked.append(i)
    def grade_run(records):
        values = [trial.loss.public_chat.extract(r["answer"]) for r in records]
        return second.replay.statuses(values, expected)
    initial, now = grade_run(original), grade_run(modified)
    if prior and prior["strict"]["codes"] != initial["codes"]:
        raise ValueError("Changed starting score")
    return dict(before=initial, after=now, available=available, additional=gained, changed=changed,
                linked=linked, digest=ROLE._digest([original, modified]))


def run():
    arms, _ = chat.methods(chat.typed.expression_engine.BINARY)
    arms.update(chat.comparisons(arms))
    result = {}
    for name, module, stem in (("first", trial, "event"), ("second", second, "event_second")):
        pairs = module.pairs()
        keys = old.pinned(stem+"_keys.json", evaluate.KEY if module is trial else second.KEY)
        expected = evaluate.validate(pairs, keys)
        prior = json.loads((ROOT/"results"/(stem+"_grade.json")).read_bytes())["split"]
        result[name] = {key: measure(arms[key], pairs, expected, prior.get(key))
                        for key in ("frozen", "first", "joint", "both", "generated")}
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
