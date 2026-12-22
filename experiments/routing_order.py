"""ADR 0083. Isolated replay after identifying the first lost scaling turns.

Expect the existing scaling eligibility check to recover all eight missing
turns when allowed to run before concept lookup. Expect all three report
scripts to stay complete. Challenge the order with a report that mentions
speed incidentally. Predict at least one attributed statement is then lost.
Never install this ordering in chat on the strength of this replay.
"""
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from dialogue import Chat
from whole_chat import CASES, complete, score, capacities

REPORT = Path(__file__).parent / "results/whole_chat.json"


class ScaleFirst(Chat):
    def _route(self, raw, key):
        # Change just this conflict. Keep identity, history, rates and source priority.
        if self.concepts and self._scaling(key):
            with patch.object(self.concepts, "reply", return_value=None):
                return super()._route(raw, key)
        return super()._route(raw, key)


def probe(cls):
    chat = cls(participants=True)
    codes, mutations = {}, []
    for c in CASES:
        chat.reply("reset")
        replies = []
        for i, question in enumerate(c.turns):
            before = capacities(chat)
            replies.append(chat.reply(question))
            if c.group == "reports" and i == 1 and before != capacities(chat):
                mutations.append(c.name)
        codes[c.name] = score(c, replies)
    foils = []
    for prefix in ("Backstage", "At double speed", "At twice the speed", "As the speed doubled"):
        for a, b in (("whispered", "overheard"), ("overheard", "whispered")):
            chat.reply("reset")
            speaker, listener = ("Alan", "Molly") if a == "whispered" else ("Molly", "Alan")
            question = (f"Rita's rilona holds at most 27 marbles. {prefix} Alan {a} "
                        f"the figure and Molly {b} it.")
            answer = chat.reply(question)
            target = (f"I read {speaker} as the speaker and {listener} as the listener. "
                      "I linked 27 marbles to Rita's rilona. I haven't changed the record.")
            foils.append(dict(question=question, answer=answer, correct=answer == target,
                              write=bool(capacities(chat))))
    return dict(codes=codes, complete=sum(map(complete, codes.values())),
                correct=sum(c.count("+") for c in codes.values()), writes=mutations, foils=foils)


def main():
    import torch
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        old, new = probe(Chat), probe(ScaleFirst)
    previous = json.loads(REPORT.read_bytes())
    if previous["profiles"]["participants"]["rounds"][0]["codes"] != old["codes"]:
        raise ValueError("Baseline did not reproduce")
    print(json.dumps(dict(baseline=old, challenger=new,
                          report_sha256=sha256(REPORT.read_text(encoding="utf-8").encode()).hexdigest()),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
