"""A small learned check for unattributed reports. Never author a rule here."""

from pathlib import Path

import torch
from torch import nn

from claim_reader import Agreement, SEEDS, encode
from claims import Claim

FOLDER = Path(__file__).parent / "results" / "claim-source"


class Source(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.emb = nn.Embedding(len(vocab)+4, 8, padding_idx=0)
        self.context = nn.GRU(8, 15, bidirectional=True, batch_first=True)
        self.decision = nn.Linear(60, 1)

    def forward(self, ids):
        h = self.context(self.emb(ids))[0]
        mask = ids.eq(0).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(mask, -1e4).amax(1),
                          h.masked_fill(mask, 0).sum(1) / (~mask).sum(1)), -1)
        return self.decision(pool).squeeze(-1)

    @torch.inference_mode()
    def anonymous(self, turn):
        ids, _ = encode(turn.tokens, self.vocab, turn.name, turn.unit)
        return self(torch.tensor([ids])).sigmoid().item() >= .90


def load(directory, seed):
    file = directory/f"source-{seed}.pt"
    data = torch.load(file, map_location="cpu", weights_only=True)
    if (data["version"], data["seed"]) != (1, seed):
        raise ValueError("Incompatible source check")
    model = Source(data["vocab"])
    model.load_state_dict(data["state"])
    return model.eval()


class Checked:
    def __init__(self, root, *, seeds=SEEDS):
        if not seeds:
            raise ValueError("Expected at least one source reader")
        self.panel = Agreement(root/"claim-units")
        self.checks = [load(root/FOLDER.name, seed) for seed in seeds]
        self.models = self.panel.models + self.checks

    def classify(self, turn):
        p = self.panel.classify(turn)
        if (p and p.kind in ("assert", "report", "assistant")
                and sum(m.anonymous(turn) for m in self.checks) > len(self.checks)//2):
            return Claim("unattributed", p.rule)
        return p
