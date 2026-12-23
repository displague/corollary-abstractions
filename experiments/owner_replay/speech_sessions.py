"""Replay all variants on opened histories, keeping the fresh key outside capture."""
import argparse
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import initial_facts_reference, items_reference, observer_vote, speech
from . import verbs_reference, verbs_sessions


COHORTS = dict(verbs=verbs_reference, opening=initial_facts_reference, items=items_reference)


def capture(factory, source):
    from dialogue import Chat

    prompts = source.schedule()
    lines = sorted({s for p in prompts for s in p})
    header = dict(factory.header)
    header["parity"] = {k: observer_vote.compare(panel, lines)
                        for k, panel in factory.panels.items()}
    chats = dict(plain=Chat())
    chats.update({k: Chat(candidate=factory(k)) for k in speech.ARMS[1:]})
    return verbs_sessions.collect(source.INPUTS, prompts, header, chats, factory,
                                  "restored", reference=factory("restored", reference=True))


def retention(factory):
    from dialogue import Chat
    import whole_chat
    result = verbs_sessions.retention("restored", setup=(factory, None, dict(factory.header)))
    case, = [c for c in whole_chat.CASES if c.name == "denial_after_fact"]
    reports = {}
    for name in speech.ARMS[1:]:
        chat = Chat(candidate=factory(name))
        turns, events = verbs_sessions.trace(chat, case.turns)
        step = events[1] or {}
        reports[name] = dict(replies=[t[0] for t in turns], heard=step.get("heard"),
                             history=step.get("lines"))
    result["denial"] = reports
    return result


def run(mode):
    factory = speech.Factory()
    if mode == "retention":
        return retention(factory)
    if mode == "fresh":
        from . import speech_reference
        return capture(factory, speech_reference)
    from . import speech_opened
    return speech_opened.grade(mode, capture(factory, COHORTS[mode]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=(*COHORTS, "retention", "fresh"))
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().cohort)))
