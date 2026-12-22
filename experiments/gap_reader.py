"""An optional pointer to an unfamiliar reporting word, with an abstention slot."""

from collections import Counter

import torch
from torch import nn

from lesson_reader import DIRECTORY as BASE, SEEDS, encode
from report_vocabulary import Gap, unknown

DIRECTORY = BASE.with_name("gap-readers")


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.embedding = nn.Embedding(len(vocab)+3, 24, padding_idx=0)
        self.gru = nn.GRU(26, 32, batch_first=True, bidirectional=True)
        self.pointer = nn.Linear(64, 1)
        self.skip = nn.Linear(128, 1)

    def forward(self, ids, suffix, caps):
        flags = torch.stack((suffix, caps), dim=-1).float()
        h = self.gru(torch.cat((self.embedding(ids), flags), dim=-1))[0]
        pad = ids.eq(0)
        pooled = torch.cat((h.masked_fill(pad[..., None], -1e4).amax(1),
                            h.masked_fill(pad[..., None], 0).sum(1)/(~pad).sum(1, keepdim=True)), -1)
        logits = self.pointer(h).squeeze(-1).masked_fill(pad, -1e4)
        return torch.cat((logits, self.skip(pooled)), 1)

    @torch.inference_mode()
    def classify(self, turn):
        logits = self(*[torch.tensor([v]) for v in encode(turn, self.vocab)])
        if not torch.isfinite(logits).all():
            return None
        confidence, pos = logits[0].softmax(0).max(0)
        if confidence >= .85 and unknown(turn, pos.item(), self.vocab):
            return Gap(pos.item())


class Panel:
    def __init__(self, models):
        self.models = models
        self.vocab = models[0].vocab
        if any(m.vocab != self.vocab for m in models):
            raise ValueError("Inconsistent gap vocabularies")

    def classify(self, turn):
        votes = [m.classify(turn) for m in self.models]
        value, count = Counter(votes).most_common(1)[0]
        return value if 2*count > len(votes) else None


def load(directory, seed):
    data = torch.load(directory/f"gap-{seed}.pt", weights_only=True, map_location="cpu")
    if (data["version"], data["seed"]) != (1, seed):
        raise ValueError("Unexpected gap checkpoint")
    model = Reader(data["vocab"])
    model.load_state_dict(data["state"])
    return model.eval()


def register(registry, root):
    registry.register("report_gap", 1, "pointer",
                      lambda: Panel([load(root/DIRECTORY.name, s) for s in SEEDS]))
