"""ADR 0083. Verify the real default against the pinned single-turn public results."""
from hashlib import sha256
import json
from unittest.mock import patch

import torch

from dialogue import Chat
from public_chat import cases, extract, files, PINS, WEIGHTS
from whole_chat import cleared
from whole_chat_cases import CASES


def check():
    prior = json.loads((WEIGHTS/"public_default.json").read_bytes())
    if files("default") != prior["checkpoints"]:
        raise ValueError("Changed public default checkpoints")
    chat = Chat()
    # Keep comparing against the frozen predecessor. Exactly two task families
    # are allowed to differ, and every revised answer has a checked label.
    predecessor = Chat(profile="reuse", expression=None)
    print("Selected", chat.profile)
    if chat.profile != "reuse":
        raise ValueError("Expected the staged selection")
    for task, (_, count, pin) in PINS.items():
        expected = prior["tasks"][task]
        if expected["total"] != count or expected["source"] != pin:
            raise ValueError("Incompatible public reference")
        h = sha256()
        for question, target in cases(task):
            chat.reply("reset")
            if not cleared(chat) or chat.local:
                raise ValueError("Retained state")
            answer = chat.reply(question)
            if task in {"multistep_arithmetic_two", "boolean_expressions"}:
                if extract(answer) != target:
                    raise ValueError(f"Expression regression on {task}")
                predecessor.reply("reset")
                if not cleared(predecessor):
                    raise ValueError("Retained predecessor state")
                answer = predecessor.reply(question)
            guess = extract(answer)
            status = "unscored" if guess is None else "correct" if guess == target else "wrong"
            h.update(json.dumps([answer, False, status]).encode()+b"\n")
        if h.hexdigest() != expected["outputs_sha256"]:
            raise ValueError(f"Changed output on {task}")
        print(task, count, "matched")


def inspect_routing():
    """Observe the unmodified answers on the three opened script losses."""
    for case in CASES:
        if case.name not in ("density_edit_and_reset", "earlier_question_expires",
                             "ratio_in_another_domain"):
            continue
        chat = Chat(participants=True)
        with patch.object(chat.concepts, "reply", wraps=chat.concepts.reply) as reader, \
                patch.object(chat, "_calculate", wraps=chat._calculate) as compute:
            answer = chat.reply(case.turns[0])
        print(case.name, "concept calls", reader.call_count, "scale calls", compute.call_count, answer)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        check()
        inspect_routing()
