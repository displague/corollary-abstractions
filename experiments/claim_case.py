"""Controlled source and speaker address experiment on a frozen predicate reader."""

from collections import Counter

import torch
from torch import nn

from claim_reader import Agreement, SEEDS, encode
from claims import Claim
from concepts import LIMIT

ROLES = ("user", "named", "unknown", "assistant")
ARMS = ("cased", "folded")


def marks(bits, arm):
    return [0, *map(int, bits)] + [0]*(LIMIT-len(bits)) if arm == "cased" else [0]*(LIMIT+1)


class Role(nn.Module):
    def __init__(self, arm, vocab):
        super().__init__()
        self.arm, self.vocab = arm, vocab
        self.emb = nn.Embedding(len(vocab)+4, 8, padding_idx=0)
        self.gru = nn.GRU(9, 16, batch_first=True, bidirectional=True)
        self.role = nn.Linear(64, len(ROLES))
        self.head = nn.Linear(32, 1)

    def forward(self, ids, case):
        x = torch.cat((self.emb(ids), case.float().unsqueeze(-1)), -1)
        h = self.gru(x)[0]
        mask = ids.eq(0).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(mask, -1e4).amax(1),
                          h.masked_fill(mask, 0).sum(1) / (~mask).sum(1)), -1)
        return self.role(pool), self.head(h).masked_fill(mask, -1e4).squeeze(-1)

    @torch.inference_mode()
    def predict(self, turn):
        ids, _ = encode(turn.tokens, self.vocab, turn.name, turn.unit)
        bits = marks(turn.capitals, self.arm)
        role, address = self(torch.tensor([ids]), torch.tensor([bits]))
        confidence, label = role[0].softmax(0).max(0)
        if confidence < .90:
            return None
        choice = ROLES[int(label)]
        if choice == "named":
            prob, who = address[0].softmax(0).max(0)
            if prob < .70 or not who:
                return None
            return choice, int(who)-1
        return choice, -1


def load(directory, arm, seed):
    data = torch.load(directory/f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (data["version"], data["roles"], data["arm"], data["seed"]) != (1, ROLES, arm, seed):
        raise ValueError("Incompatible role reader")
    net = Role(arm, data["vocab"])
    net.load_state_dict(data["state"])
    return net.eval()


class RolePanel:
    def __init__(self, root, arm, *, seeds=SEEDS):
        if arm not in ARMS or not seeds:
            raise ValueError("Expected a role reader")
        self.panel = Agreement(root/"claim-units")
        self.checks = [load(root/"claim-initials", arm, seed) for seed in seeds]
        self.models = self.panel.models + self.checks

    def classify(self, turn):
        p = self.panel.classify(turn)
        if not p or p.kind not in ("assert", "report", "assistant"):
            return p
        decision, votes = Counter(m.predict(turn) for m in self.checks).most_common(1)[0]
        if decision is None or votes <= len(self.checks)//2:
            return p
        role, address = decision
        if role == "named":
            return Claim("report", p.rule, address)
        if role == "unknown":
            return Claim("unattributed", p.rule)
        if role == "assistant":
            return Claim("assistant", p.rule)
        return p
