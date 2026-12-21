"""Read the direction of a rate query. No access to labels, fact values or answers."""

from pathlib import Path

import torch
from torch import nn

from external_rates import LABELS, MAX_TOKENS, NUM, PASS

SEEDS = (11, 23, 47)
DIRECTORY = Path(__file__).parent / "results" / "source-rates"


def encode(tokens, prior, vocab, *, unordered):
    if unordered:
        tokens = sorted(tokens)
    ids = [vocab.get(t, 1) for t in tokens]
    return ids + [0]*(MAX_TOKENS-len(ids)), tokens.index(NUM), int(bool(prior))


def batch(inputs):
    return tuple(torch.tensor(col) for col in zip(*inputs, strict=True))


class Reader(nn.Module):
    def __init__(self, vocab, unordered=False):
        super().__init__()
        self.vocab = vocab
        self.unordered = unordered
        self.embedding = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.context = nn.GRU(16, 20, batch_first=True, bidirectional=True)
        self.head = nn.Sequential(nn.Linear(41, 24), nn.Tanh(), nn.Linear(24, len(LABELS)))

    def forward(self, ids, pos, prior):
        state, _ = self.context(self.embedding(ids))
        hidden = state[torch.arange(len(pos), device=ids.device), pos]
        return self.head(torch.cat((hidden, prior.float().unsqueeze(1)), 1))

    @torch.inference_mode()
    def classify(self, request):
        encoded = encode(request.tokens, request.prior, self.vocab, unordered=self.unordered)
        logits = self(*batch([encoded]))[0]
        return LABELS[int(logits.argmax())]


def load(directory, arm, seed):
    checkpoint = torch.load(directory / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if checkpoint["arm"] != arm or checkpoint["seed"] != seed:
        raise ValueError("Unexpected source reader")
    model = Reader(checkpoint["vocab"], arm == "sorted")
    model.load_state_dict(checkpoint["state"])
    return model.eval()


def consensus(models, request):
    votes = [model.classify(request) for model in models]
    return votes[0] if len(votes) == len(SEEDS) and len(set(votes)) == 1 else PASS
