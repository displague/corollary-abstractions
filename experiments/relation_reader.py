"""Learn semantic roles and predicates. The input hides literal quantities."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from concepts import LIMIT
from relation_types import ACTIONS, NUMERALS, Parse

DIRECTORY = Path(__file__).parent / "results" / "grammar-relations"
SEEDS = (11, 23, 47)
ARMS = ("ordered", "bag", "transfer")


def encode(tokens, vocab):
    ids = [2] + [3 if t.isdecimal() or t in NUMERALS else vocab.get(t, 1) for t in tokens]
    plural = [0] + [int(t.endswith("s")) for t in tokens]
    pad = [0] * (LIMIT + 1 - len(ids))
    return ids + pad, plural + pad


class Reader(nn.Module):
    def __init__(self, arm, vocab, prior=None):
        super().__init__()
        self.arm, self.vocab, self.prior = arm, vocab, prior
        self.words = nn.Embedding(len(vocab) + 4, 32, padding_idx=0)
        width = 33
        if arm == "transfer":
            self.base_words = nn.Embedding(len(prior) + 4, 24, padding_idx=0)
            self.base = nn.GRU(25, 40, batch_first=True, bidirectional=True)
            self.base_words.requires_grad_(False)
            self.base.requires_grad_(False)
            width += 80
        if arm == "bag":
            # Local word features and an invariant pool. No position embeddings.
            self.local = nn.Sequential(nn.Linear(width, 96), nn.Tanh())
        else:
            self.sequence = nn.GRU(width, 48, batch_first=True, bidirectional=True)
        self.act = nn.Sequential(nn.Linear(192, 64), nn.Tanh(), nn.Linear(64, len(ACTIONS)))
        self.roles = nn.Sequential(nn.Linear(288, 64), nn.Tanh(), nn.Linear(64, 4))

    def frozen(self, base_ids, ends):
        return self.base(torch.cat((self.base_words(base_ids), ends.float().unsqueeze(-1)), -1))[0]

    def forward(self, ids, ends, features=None):
        x = torch.cat((self.words(ids), ends.float().unsqueeze(-1)), dim=2)
        if features is not None:
            x = torch.cat((x, features), dim=2)
        h = self.local(x) if self.arm == "bag" else self.sequence(x)[0]
        mask = ids.eq(0).unsqueeze(-1)
        pooled = torch.cat((h.masked_fill(mask, -1e4).amax(1),
                            h.masked_fill(mask, 0).sum(1) / (~mask).sum(1)), -1)
        full = torch.cat((h, pooled.unsqueeze(1).expand(-1, h.size(1), -1)), -1)
        return self.act(pooled), self.roles(full).masked_fill(mask, -1e4)

    @torch.inference_mode()
    def classify(self, request):
        ids, ends = [torch.tensor([a]) for a in encode(request.tokens, self.vocab)]
        features = None
        if self.prior is not None:
            base_ids, _ = encode(request.tokens, self.prior)
            features = self.frozen(torch.tensor([base_ids]), ends)
        logits, positions = self(ids, ends, features)
        score, index = logits[0].softmax(-1).max(0)
        if score < .70 or int(index) == 0:
            return Parse("pass")
        return Parse(ACTIONS[int(index)], *(positions[0].argmax(0) - 1).tolist())


def load(directory, arm, seed):
    ck = torch.load(directory / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (ck["version"], ck["seed"], ck["arm"], tuple(ck["actions"])) != (1, seed, arm, ACTIONS):
        raise ValueError("Incompatible relationship reader")
    net = Reader(arm, ck["vocab"], ck["prior"])
    net.load_state_dict(ck["state"])
    return net.eval()


class Panel:
    def __init__(self, directory, arm="ordered"):
        self.models = [load(directory, arm, seed) for seed in SEEDS]

    def classify(self, request):
        proposal, n = Counter(m.classify(request) for m in self.models).most_common(1)[0]
        return proposal if n >= 2 else Parse("pass")
