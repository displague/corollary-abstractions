"""Run the frozen lexical treatments and verify old controls. See LEXICAL.md."""
import argparse
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import items_audit, items_reference, items_score, lexical, live, observer_vote
from . import speech_sessions, verbs_score, verbs_sessions


def capture(factory, source):
    from dialogue import Chat
    prompts = source.schedule()
    lines = sorted({s for p in prompts for s in p})
    header = dict(factory.header)
    header["parity"] = {k: observer_vote.compare(panel, lines)
                        for k, panel in factory.panels.items()}
    chats = dict(plain=Chat())
    chats.update({k: Chat(candidate=factory(k)) for k in factory.arms[1:]})
    return verbs_sessions.collect(source.INPUTS, prompts, header, chats, factory,
                                  factory.selected, reference=factory(reference=True))


def dropped(factory):
    from dialogue import Chat
    candidate, reference = Chat(candidate=factory()), Chat(candidate=factory(reference=True))
    for chat in (candidate, reference):
        verbs_sessions.old.prepare(chat)
    output = []
    for prompt in items_reference.schedule():
        for drop in (0, 1):
            script = (prompt[1-drop], *prompt[2:])
            result = verbs_sessions.trace(candidate, script)
            if verbs_sessions.trace(reference, script) != result:
                raise ValueError("Changed dropped-source history")
            output.append({factory.selected: result})
    keys = live.read("items_keys.json", items_score.KEYS)
    labels = verbs_score.expected(items_reference.rows(), keys)
    return items_audit.missing(output, labels, factory.selected)


def retention(factory):
    from dialogue import Chat
    import whole_chat
    result = verbs_sessions.retention(factory.selected, setup=(factory, None, dict(factory.header)))
    case, = [c for c in whole_chat.CASES if c.name == "denial_after_fact"]
    turns, events = verbs_sessions.trace(Chat(candidate=factory()), case.turns)
    step = events[1] or {}
    result["denial"] = dict(replies=[t[0] for t in turns], heard=step.get("heard"),
                            history=step.get("lines"))
    result["dropped"] = dropped(factory)
    return result


def votes(factory, rows):
    return [[factory.decide(learn.tokenize(s)) for s in r["statements"]] for r in rows]


def paired(factory):
    from . import speech_score as score
    data = capture(factory, score.fresh)
    rows, keys = score.fresh.rows(), live.read("speech_keys.json", score.KEY)
    decisions = votes(factory, rows)
    return dict(inputs=score.fresh.INPUTS, keys=score.KEY, header=data["header"],
                decisions={k: score.authority([[d[k] for d in pair] for pair in decisions], keys)
                           for k in factory.arms[1:]},
                methods={k: score.conversation(rows, keys, v, data["traces"].get(k))
                         for k, v in data["methods"].items()})


def opened(factory, mode):
    from . import speech_opened
    if mode == "speech":
        result = paired(factory)
        filename = "speech_fresh.json"
    else:
        result = speech_opened.grade(mode, capture(factory, speech_sessions.COHORTS[mode]))
        filename = f"speech_{mode}.json"
    prior = json.loads((lexical.fit.DIRECTORY.parent/filename).read_bytes())
    for k in lexical.CONTROLS:
        old, new = prior["methods"][k], result["methods"][k]
        if mode == "speech":
            matched = dict(old, timing=None) == dict(new, timing=None)
            if k != "plain":
                matched &= prior["decisions"][k] == result["decisions"][k]
        else:
            matched = (dict(old["primary"], ms_per_hit=None) == dict(new["primary"], ms_per_hit=None)
                       and old["transcripts"] == new["transcripts"]
                       and prior["audit"].get(k) == result["audit"].get(k))
        if not matched:
            raise ValueError(f"Changed {k} on {mode}")
    result["matched"] = lexical.CONTROLS
    return result


def run(mode):
    factory = lexical.Factory()
    if mode == "retention":
        return retention(factory)
    if mode == "fresh":
        from . import lexical_reference
        return capture(factory, lexical_reference)
    return opened(factory, mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=(*speech_sessions.COHORTS, "speech", "retention", "fresh"))
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().cohort)))
