"""Drop each opening in turn before learning which one a proposal targets."""
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import items_reference, items_sessions, verbs_sessions


def run():
    from dialogue import Chat

    factory = items_sessions.Factory()
    chats = {name: Chat(candidate=factory(name)) for name in ("items", "reference", "omit")}
    for chat in chats.values():
        verbs_sessions.old.prepare(chat)
    output = []
    for prompt in items_reference.schedule():
        for drop in (0, 1):
            script = (prompt[1-drop], *prompt[2:])
            histories = {name: verbs_sessions.trace(chat, script) for name, chat in chats.items()}
            if histories.pop("reference") != histories["items"]:
                raise ValueError("Changed source history")
            output.append(histories)
    return dict(inputs=items_reference.INPUTS, pins=items_sessions.PINS, runs=output)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run()))
