"""A joint intent and token role reader. No record, object names or values in weights."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from concepts import LIMIT
from object_roles import ACTIONS, TAGS, Reading
from relation_types import NUMERALS

DIRECTORY = Path(__file__).parent / "results" / "object-readers"
SEEDS = (11, 23, 47)


def encode(tokens, vocab, *, item=None, unit=None):
    matches = {}
    if item and unit and "<item>" in vocab:
        matches = {item: vocab["<item>"], unit: vocab["<unit>"], unit[:-1]: vocab["<unit>"]}
    words = [2 if w.isdecimal() or w in NUMERALS else matches.get(w, vocab.get(w, 1))
             for w in tokens]
    suffix = [int(w.endswith("s")) for w in tokens]
    pad = [0] * (LIMIT - len(tokens))
    return words + pad, suffix + pad


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.words = nn.Embedding(len(vocab)+3, 36, padding_idx=0)
        self.context = nn.GRU(37, 56, batch_first=True, bidirectional=True)
        self.intent = nn.Sequential(nn.Linear(224, 64), nn.Tanh(), nn.Linear(64, len(ACTIONS)))
        self.role = nn.Sequential(nn.Linear(112, 64), nn.Tanh(), nn.Linear(64, len(TAGS)))

    def forward(self, tokens, suffix):
        x = torch.cat((self.words(tokens), suffix.float().unsqueeze(-1)), dim=-1)
        h = self.context(x)[0]
        mask = tokens.eq(0).unsqueeze(-1)
        pooled = torch.cat((h.masked_fill(mask, 0).sum(1) / (~mask).sum(1),
                            h.masked_fill(mask, -1e4).amax(1)), dim=-1)
        return self.intent(pooled), self.role(h)

    @torch.inference_mode()
    def classify(self, utterance):
        data = encode(utterance.tokens, self.vocab, item=getattr(utterance, "item", None),
                      unit=getattr(utterance, "unit", None))
        inputs = [torch.tensor([v]) for v in data]
        intent, tags = self(*inputs)
        confidence, index = intent[0].softmax(0).max(0)
        action = ACTIONS[int(index)]
        if confidence < (.95 if action in ("define", "pass") else .75):
            return None
        if action == "pass":
            return Reading(action, ())
        labels = tags[0, :len(utterance.tokens)].argmax(-1).tolist()
        return Reading(action, tuple(TAGS[i] for i in labels))


def load(directory, seed, arm="joint"):
    data = torch.load(directory / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (("<item>" in data["vocab"]) != (arm in ("bound", "scope"))
            or data.get("scope", False) != (arm == "scope")):
        raise ValueError("Mismatched binding vocabulary")
    if (data["version"], data["seed"], data["tags"], data["actions"]) != (1, seed, TAGS, ACTIONS):
        raise ValueError("Unexpected object-reader schema")
    model = Reader(data["vocab"])
    model.load_state_dict(data["state"])
    return model.eval()


class Panel:
    def __init__(self, directory, arm="joint"):
        self.models = [load(directory, seed, arm) for seed in SEEDS]

    def classify(self, utterance):
        result, n = Counter(m.classify(utterance) for m in self.models).most_common(1)[0]
        if result is None or n < (3 if result.action == "define" else 2):
            return None
        return result
