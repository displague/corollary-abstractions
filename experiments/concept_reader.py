"""Concept reader v1. Choose a dialogue act and copy positions from the input."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from concepts import ACTS, LIMIT, Proposal
from external_rates import NUMBERS

DIRECTORY = Path(__file__).parent / "results" / "concept-readers"
SEEDS = (11, 23, 47)


def encode(tokens, vocab):
    """Do not expose the magnitude, definition, count or stored facts to the network."""
    ids = [2] + [3 if t.isdecimal() or t in NUMBERS else vocab.get(t, 1) for t in tokens]
    ends = [0] + [int(t.endswith("s")) for t in tokens]
    pad = [0] * (LIMIT + 1 - len(ids))
    return ids + pad, ends + pad


class English(nn.Module):
    def __init__(self, vocab, tags):
        super().__init__()
        self.vocab = vocab
        self.lexicon = nn.Embedding(len(vocab) + 4, 24, padding_idx=0)
        self.encoder = nn.GRU(25, 40, batch_first=True, bidirectional=True)
        self.tags = nn.Linear(80, tags)
        self.intent = nn.Sequential(nn.Linear(160, 48), nn.Tanh(), nn.Linear(48, len(ACTS)))
        self.pointers = nn.Linear(80, 3)

    def contextualize(self, ids, ends):
        emb = torch.cat((self.lexicon(ids), ends.unsqueeze(-1).float()), dim=-1)
        return self.encoder(emb)[0]

    def forward(self, ids, ends):
        h = self.contextualize(ids, ends)
        mask = ids.eq(0).unsqueeze(-1)
        summary = torch.cat((h[:, 0], h.masked_fill(mask, -1e4).amax(1)), dim=-1)
        return self.intent(summary), self.pointers(h).masked_fill(mask, -1e4)

    @torch.inference_mode()
    def classify(self, request):
        data = [torch.tensor([x]) for x in encode(request.tokens, self.vocab)]
        logits, addresses = self(*data)
        score, ix = logits[0].softmax(-1).max(0)
        if score < .75:
            return Proposal("pass")
        return Proposal(ACTS[int(ix)], *(addresses[0].argmax(0) - 1).tolist())


def load(directory, arm, seed):
    ck = torch.load(directory / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (ck["schema"], ck["arm"], ck["seed"], tuple(ck["acts"])) != (1, arm, seed, ACTS):
        raise ValueError("Incompatible concept checkpoint")
    model = English(ck["vocab"], ck["tags"])
    model.load_state_dict(ck["state"])
    return model.eval()


class Panel:
    """Three independent readers must give at least two identical proposals."""
    def __init__(self, directory, arm):
        self.models = [load(directory, arm, seed) for seed in SEEDS]

    def classify(self, request):
        votes = Counter(m.classify(request) for m in self.models)
        best, count = votes.most_common(1)[0]
        return best if count >= 2 else Proposal("pass")
