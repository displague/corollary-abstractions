"""ADR 0078. Six address proposals for a single report, with optional verb features."""

from collections import Counter
from dataclasses import astuple
from hashlib import sha256
import json
from pathlib import Path

import torch
from torch import nn

from concepts import LIMIT
import participant_lexicon as lexicon

ROOT = Path(__file__).resolve().parent / "results"
ARMS = ("external", "closed")
SEEDS = (11, 23, 47)
WIDTH = lexicon.WIDTH + 2
PAD = (0,) * WIDTH
MISSING = (0,) * lexicon.WIDTH


def encode(turn, vocab, domains):
    if len(turn.quantities) != 1 or not 0 < len(turn.tokens) <= LIMIT:
        raise ValueError("Expected a single quantity")
    n, _ = turn.quantities[0]
    tokens = [(2 if i == n else vocab.get(word, 1), int(cap), *domains.get(word, MISSING))
              for i, (word, cap) in enumerate(zip(turn.tokens, turn.capitals, strict=True))]
    return tokens + [PAD] * (LIMIT - len(tokens))


class Reader(nn.Module):
    def __init__(self, vocab, domains):
        super().__init__()
        self.vocab = vocab
        self.domains = domains
        self.words = nn.Embedding(len(vocab)+3, 24, padding_idx=0)
        self.context = nn.GRU(24+WIDTH-1, 32, batch_first=True, bidirectional=True)
        self.gate = nn.Linear(64, 1)
        self.addresses = nn.Linear(64, 6)

    def forward(self, x):
        ids = x[:, :, 0]
        if self.training:
            mask = torch.rand(ids.shape, device=x.device).lt(.35)
            ids = ids.masked_fill(mask & ids.ge(3), 1)
        data = torch.cat((self.words(ids), x[:, :, 1:].float()), -1)
        h = self.context(data)[0]
        padding = ids.eq(0).unsqueeze(-1)
        gate = self.gate(h.masked_fill(padding, -1e4).amax(1)).squeeze(-1)
        return gate, self.addresses(h).masked_fill(padding, -1e4)

    @torch.inference_mode()
    def predict(self, turn):
        if len(turn.quantities) != 1:
            return None
        x = torch.tensor([encode(turn, self.vocab, self.domains)])
        gate, scores = self(x)
        if not torch.isfinite(gate).all() or not torch.isfinite(scores).all() or gate.item() <= 0:
            return None
        return tuple(scores[0].argmax(0).tolist())

    def classify(self, turn):
        from owned import Participants

        positions = self.predict(turn)
        return Participants(*positions) if positions is not None else None


def _summary(items, limit):
    extra = len(items) - limit
    return ", ".join(items[:limit]) + (f" (+{extra} more)" if extra > 0 else "")


class Panel:
    def __init__(self, models, *, wordnet=False):
        if len(models) != len(SEEDS):
            raise ValueError("Expected one reader per seed")
        self.models = models
        self.wordnet = wordnet
        self.native = None

    def wordnet_trace(self, turn):
        """Render shared input features only, without another prediction or source read."""
        if not self.wordnet:
            return ""
        first = self.models[0]
        rows = encode(turn, first.vocab, first.domains)
        if any(encode(turn, m.vocab, m.domains) != rows for m in self.models[1:]):
            return ""
        new, missing, known = [], [], []
        seen = set()
        for word, (index, capital, *flags) in zip(turn.tokens, rows):
            if index == 2 or not word.isalpha() or word in seen:
                continue
            seen.add(word)
            label = word.capitalize() if capital else word
            if len(label) > 32:
                label = label[:31] + "…"
            categories = [key.removeprefix("verb.") for key, bit in
                          zip(lexicon.DOMAINS, flags, strict=True) if bit]
            if categories:
                target = new if index == 1 else known
                target.append(f"{label} ({_summary(categories, 4)})")
            elif index == 1:
                missing.append(label)
        lines = ["Open English WordNet 2025 · Possible verb categories by spelling. No sense selected."]
        if new:
            lines.append("Outside the reader's vocabulary · " + _summary(new, 6))
        if missing:
            lines.append("Outside the vocabulary with no verb match · " + _summary(missing, 8))
        if known:
            lines.append("In the reader's vocabulary · " + _summary(known, 4))
        if not new and not known:
            lines.append("No verb categories matched.")
        return "\n".join(lines)

    def classify(self, turn):
        from owned import Participants

        if self.native is not None and len(turn.quantities) == 1:
            votes = self.native.votes(turn)
        else:
            votes = [m.classify(turn) for m in self.models]
        if any(type(v) is not Participants or any(type(i) is not int for i in astuple(v))
               for v in votes if v is not None):
            return None
        return next((v for v, n in Counter(votes).items() if n >= 2), None)


def path(root, arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown participant reader")
    return root / "participant-readers" / f"{arm}-{seed}.pt"


def metadata(arm, seed, dataset):
    return dict(version=1, arm=arm, seed=seed, training=dataset,
                wordnet=lexicon.SHA256 if arm == "external" else None)


def load(root, arm, seed, domains, dataset):
    saved = torch.load(path(root, arm, seed), map_location="cpu", weights_only=True)
    meta, vocab = saved["meta"], saved["vocab"]
    if (meta != metadata(arm, seed, dataset)
            or not all(type(k) is str and type(v) is int for k, v in vocab.items())
            or sorted(vocab.values()) != list(range(3, len(vocab)+3))
            or bool(domains) != (arm == "external")):
        raise ValueError("Incompatible participant reader")
    net = Reader(vocab, domains)
    net.load_state_dict(saved["state"], strict=True)
    if not all(torch.isfinite(p).all() for p in net.parameters()):
        raise ValueError("Nonfinite participant reader")
    return net.eval()


def register(registry, root, datasets=None):
    def build(arm):
        domains = lexicon.load() if arm == "external" else {}
        if datasets is None:
            frozen = json.loads((root / "participant_history.json").read_bytes())
            for seed in SEEDS:
                file = path(root, arm, seed)
                if sha256(file.read_bytes()).hexdigest() != frozen["hashes"][file.relative_to(root).as_posix()]:
                    raise ValueError("Participant checkpoint differs from the frozen trial")
            expected = frozen["training"][arm]["digest"]
        else:
            expected = datasets[arm]
        panel = Panel([load(root, arm, s, domains, expected) for s in SEEDS], wordnet=arm == "external")
        if panel.wordnet and datasets is None:
            try:
                from participant_native import select
            except ImportError:
                pass
            else:
                panel.native = select(panel.models)
        return panel

    for arm in ARMS:
        registry.register("participants", 1, arm, lambda a=arm: build(a))
