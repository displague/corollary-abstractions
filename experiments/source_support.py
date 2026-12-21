"""Score a proposed conversion and its inverse with the same learned function."""

from pathlib import Path

import torch
from torch import nn

from external_rates import KEEP, MARKS, PASS, ROLES
from source_reader import batch, encode

DIRECTORY = Path(__file__).parent / "results" / "source-support"


def mirror(tokens):
    return tuple(MARKS[1-MARKS.index(w)] if w in MARKS else w for w in tokens)


def alternatives(tokens, prior, vocab):
    for k, role in enumerate(ROLES):
        # Name the proposed given role first in both coordinate systems.
        inputs = mirror(tokens) if k else tokens
        yield encode(inputs, role == prior, vocab, unordered=False)


class Support(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.embedding = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.context = nn.GRU(16, 24, batch_first=True, bidirectional=True)
        self.judge = nn.Sequential(nn.Linear(97, 24), nn.Tanh(), nn.Linear(24, 1))

    def forward(self, ids, pos, prior):
        state, _ = self.context(self.embedding(ids))
        hidden = state[torch.arange(len(pos), device=ids.device), pos]
        summary = state.masked_fill((ids == 0).unsqueeze(-1), -1e4).amax(1)
        evidence = torch.cat((hidden, summary, prior.float().unsqueeze(1)), 1)
        scores = self.judge(evidence).reshape(-1, 2)
        return torch.cat((scores, torch.zeros_like(scores[:, :1])), dim=1)

    @torch.inference_mode()
    def classify(self, request):
        inputs = batch(list(alternatives(request.tokens, request.prior, self.vocab)))
        score, index = self(*inputs)[0].softmax(-1).max(0)
        if index == 2 or score < .85:
            return PASS
        label = ROLES[int(index)]
        if not set(request.tokens).intersection(MARKS) and label == request.prior:
            return KEEP
        return label


def load(directory, seed):
    checkpoint = torch.load(directory / f"support-{seed}.pt", map_location="cpu", weights_only=True)
    if checkpoint["seed"] != seed:
        raise ValueError("Unexpected support reader")
    model = Support(checkpoint["vocab"])
    model.load_state_dict(checkpoint["state"])
    return model.eval()
