"""After review of ADR 0087. Change only the queried object in opened scripts."""
import re

from transfer_blind import CASES
from transfer_oracle import FRAMES
from transfer_roles import tokens


def contrasts():
    for key, turns, gold in CASES:
        if len(gold) != 2:
            continue
        unit = tokens(turns[0])[FRAMES[key][0][4]]
        old = turns[-2]
        forms = (unit, unit.removesuffix("s"), unit.removesuffix("es"))
        new, n = re.subn(r"\b(?:"+"|".join(map(re.escape, forms))+r")\b", "dollars", old, flags=re.I)
        if n != 1 or old == new:
            raise ValueError(f"Expected one explicit unit on {key}")
        yield key, turns[:-2], old, new, gold[0]


def probe(chat, extract):
    def test(context, request):
        chat.reply("reset")
        for turn in context:
            chat.reply(turn)
        return extract(chat.reply(request))
    for key, context, original, changed, gold in contrasts():
        yield key, test(context, original), test(context, changed), gold


if __name__ == "__main__":
    import torch
    from role_chat import Candidate, Chat, public
    torch.set_num_threads(1)
    with torch.inference_mode():
        for row in probe(Chat(profile="reuse", candidate=Candidate()), public.extract):
            print(*row)
