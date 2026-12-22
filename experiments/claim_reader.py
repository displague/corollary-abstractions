"""Predict whether a rule was taught, its meaning and whose claim it is."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from claims import Claim, KINDS, OPS
from concepts import LIMIT
from relation_types import NUMERALS, Parse

DIRECTORY = Path(__file__).parent / "results" / "claim-readers"
SEEDS = (11, 23, 47)
ARMS = ("marked", "plain", "pool")


def encode(tokens, vocab, name, unit):
    # Same IDs at training and test for the stored term and its unit.
    refs = {name: 4, unit: 5, unit[:-1]: 5} if "<item>" in vocab else {}
    words = [2] + [3 if w.isdecimal() or w in NUMERALS else refs.get(w, vocab.get(w, 1))
                   for w in tokens]
    ends = [0] + [int(w.endswith("s")) for w in tokens]
    pad = [0] * (LIMIT+1 - len(words))
    return words+pad, ends+pad


class Reader(nn.Module):
    def __init__(self, arm, vocab):
        super().__init__()
        self.arm, self.vocab = arm, vocab
        self.emb = nn.Embedding(len(vocab)+4, 40, padding_idx=0)
        if arm == "pool":
            self.local = nn.Sequential(nn.Linear(41, 120), nn.Tanh())
        else:
            self.context = nn.GRU(41, 60, batch_first=True, bidirectional=True)
        self.stance = nn.Sequential(nn.Linear(240, 64), nn.Tanh(), nn.Linear(64, len(KINDS)))
        self.op = nn.Sequential(nn.Linear(240, 64), nn.Tanh(), nn.Linear(64, len(OPS)))
        self.pointer = nn.Sequential(nn.Linear(120, 64), nn.Tanh(), nn.Linear(64, 5))

    def forward(self, ids, ends):
        x = torch.cat((self.emb(ids), ends.unsqueeze(-1).float()), -1)
        h = self.local(x) if self.arm == "pool" else self.context(x)[0]
        mask = ids.eq(0).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(mask, -1e4).amax(1),
                          h.masked_fill(mask, 0).sum(1) / (~mask).sum(1)), -1)
        return self.stance(pool), self.op(pool), self.pointer(h).masked_fill(mask, -1e4)

    @torch.inference_mode()
    def classify(self, turn):
        data = encode(turn.tokens, self.vocab, turn.name, turn.unit)
        kind, op, addresses = self(*[torch.tensor([x]) for x in data])
        conf, index = kind[0].softmax(0).max(0)
        strength, condition = op[0].softmax(0).max(0)
        if int(index) == 0:
            return Claim("other", Parse("pass"))
        action = KINDS[int(index)]
        if conf < (.9 if action == "assert" else .60):
            return None
        a, b, n, u, person = (addresses[0].argmax(0)-1).tolist()
        reading = Parse(OPS[int(condition)], a, b, n, u) if strength >= .70 else Parse("pass")
        return Claim(action, reading, person if action == "report" else -1)


def load(directory, arm, seed):
    data = torch.load(directory / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (data["version"], data["arm"], data["seed"], data["ops"], data["kinds"]) != (
            1, arm, seed, OPS, KINDS):
        raise ValueError("Incompatible claim reader")
    model = Reader(arm, data["vocab"])
    model.load_state_dict(data["state"])
    return model.eval()


class Panel:
    def __init__(self, directory, arm="marked"):
        self.models = [load(directory, arm, seed) for seed in SEEDS]

    def classify(self, turn):
        votes = [m.classify(turn) for m in self.models]
        top, n = Counter(votes).most_common(1)[0]
        if n >= 2:
            return top
        # The status may be clear even when the exact predicate is disputed.
        stances = Counter((v.kind, v.speaker) for v in votes if v and v.kind != "assert")
        for (kind, who), count in stances.items():
            if count >= 2:
                return Claim(kind, Parse("pass"), who)
        return None
