"""Learn token offsets for an asserted transfer or a signed change question.

Before synthetic checks: predict that on matched capitalization, number and
position cues, words let a small reader distinguish transfers from negations,
reports and hypotheticals and learn both directions. A blind reader should
collapse spelling-only contrasts. Expect a fit on 3,000 short utterances to
take under 20 seconds with one CPU thread. Synthetic capacity says nothing
about safety or performance on fresh wording.

Kinds 0, 1 and 2 denote no usable frame, a transfer and a question. The five
pointers address giver, recipient, amount, unit and question target. A caller
must check the proposed frame before applying any change to a ledger.
"""

from collections import Counter
from pathlib import Path
import re

import torch
from torch import nn


FORMAT = "transfer-roles-v1"
WIDTH = 64
MAX_WORDS = 2048
BATCH = 64
EPOCHS = 10
NONE = (0, -1, -1, -1, -1, -1)


def tokens(raw):
    return tuple(re.findall(r"[A-Za-z]+|[0-9]+", raw))


def _vocabulary(rows):
    counts = Counter(w.lower() for words in rows for w in words if w.isalpha())
    words = sorted((w for w in counts if counts[w] >= 2), key=lambda w: (-counts[w], w))
    return {w: i for i, w in enumerate(words[:MAX_WORDS], 2)}


def _encode(rows, vocab, blind):
    # Zero is padding or a word without an embedding. One represents any number.
    # Shape features distinguish valid tokens even when spelling is unavailable.
    ids, shapes = [], []
    for words in rows:
        n = len(words)
        counts = Counter(w.lower() for w in words)
        ids.append([
            1 if w.isdigit() else 0 if blind else vocab.get(w.lower(), 0)
            for w in words
        ] + [0] * (WIDTH - n))
        shapes.append([
            (w[0].isupper(), w.isdigit(), i / n, (n - i) / WIDTH,
             not blind and w.isalpha() and counts[w.lower()] > 1)
            for i, w in enumerate(words)
        ] + [(0,) * 5] * (WIDTH - n))
    return torch.tensor(ids), torch.tensor(shapes, dtype=torch.float32)


def _validate(words, label):
    if (not 1 <= len(words) <= WIDTH or len(label) != 6
            or any(type(x) is not int for x in label) or label[0] not in range(3)):
        raise ValueError("Invalid frame or utterance length")
    kind, *pointers = label
    active = ((), (0, 1, 2, 3), (4,))[kind]
    for role, p in enumerate(pointers):
        if role in active:
            if not 0 <= p < len(words) or words[p].isdigit() != (role == 2):
                raise ValueError("Bad role pointer")
        elif p != -1:
            raise ValueError("Unused role must be -1")
    if len({pointers[i] for i in active}) != len(active):
        raise ValueError("Repeated role pointer")


class Reader(nn.Module):
    def __init__(self, vocab, seed, *, blind=False):
        super().__init__()
        self.vocab, self.seed, self.blind = vocab, seed, blind
        self.embedding = nn.Embedding(len(vocab) + 2, 16, padding_idx=0)
        # Radius 3 + 4 + 8 + 16 + 32 covers the entire bounded utterance.
        self.local = nn.Conv1d(21, 32, 7, padding=3)
        self.context = nn.ModuleList(
            nn.Conv1d(32, 32, 5, dilation=d, padding=2*d) for d in (2, 4, 8, 16)
        )
        self.dropout = nn.Dropout(.1)
        self.kind = nn.Linear(32, 3)
        self.roles = nn.Conv1d(32, 5, 1)

    def forward(self, ids, shapes):
        valid = shapes[:, :, 3] > 0
        digits = shapes[:, :, 1] > 0
        words = valid & ~digits
        padding = ~valid.unsqueeze(1)
        embeds = self.embedding(ids)
        if self.training:
            # Train with occasional missing words to expose the unknown-word case.
            embeds = embeds.masked_fill((torch.rand_like(shapes[:, :, :1]) < .05), 0)
        x = torch.cat((embeds, shapes), dim=-1)
        h = self.local(x.transpose(1, 2)).relu().masked_fill(padding, 0)
        for layer in self.context:
            h = (h + layer(self.dropout(h))).relu().masked_fill(padding, 0)
        kinds = self.kind(h.amax(-1))
        legal = torch.stack((words, words, digits, words, words), dim=1)
        # Finite sentinel keeps losses well-defined for ignored, empty role rows.
        return kinds, self.roles(h).masked_fill(~legal, -1e9)

    @torch.inference_mode()
    def predict_many(self, texts):
        rows = [tokens(raw) for raw in texts]
        results = [NONE] * len(rows)
        indices = [i for i, row in enumerate(rows) if 1 <= len(row) <= WIDTH]
        for start in range(0, len(indices), BATCH):
            batch = indices[start:start+BATCH]
            x = _encode([rows[i] for i in batch], self.vocab, self.blind)
            kinds, roles = self(*x)
            for i, kind, pointers in zip(
                batch, kinds.argmax(1).tolist(), roles.argmax(2).tolist(), strict=True
            ):
                if not kind:
                    continue
                label = ((1, *pointers[:4], -1) if kind == 1
                         else (2, -1, -1, -1, -1, pointers[4]))
                try:
                    _validate(rows[i], label)
                except ValueError:
                    continue
                results[i] = label
        return results

    def predict(self, raw):
        return self.predict_many([raw])[0]


def train(rows, seed, *, blind=False):
    """Fit on CPU. The driver sets torch.set_num_threads(1) before training."""
    raw, labels = zip(*rows, strict=True)
    texts = [tokens(r) for r in raw]
    for words, label in zip(texts, labels, strict=True):
        _validate(words, label)
    vocab = _vocabulary(texts)
    ids, shapes = _encode(texts, vocab, blind)
    targets = torch.tensor(labels)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, seed, blind=blind)
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for idx in torch.randperm(len(texts)).split(BATCH):
                kinds, roles = model(ids[idx], shapes[idx])
                label = targets[idx]
                pointers = label[:, 1:]
                loss = nn.functional.cross_entropy(kinds, label[:, 0])
                loss = loss + nn.functional.cross_entropy(
                    roles.transpose(1, 2), pointers, ignore_index=-1, reduction="sum"
                ) / (pointers >= 0).sum().clamp_min(1)
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
        return model.eval()


def save(model, path):
    with Path(path).open("xb") as stream:
        torch.save(dict(format=FORMAT, vocab=model.vocab, seed=model.seed,
                        blind=model.blind, state=model.state_dict()), stream)


def load(path):
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    vocab = bundle.get("vocab") if isinstance(bundle, dict) else None
    if (not isinstance(vocab, dict) or len(vocab) > MAX_WORDS
            or bundle.get("format") != FORMAT or type(bundle.get("seed")) is not int
            or type(bundle.get("blind")) is not bool or not isinstance(bundle.get("state"), dict)
            or any(type(w) is not str or not re.fullmatch("[a-z]+", w) or type(i) is not int
                   for w, i in vocab.items())
            or sorted(vocab.values()) != list(range(2, len(vocab) + 2))):
        raise ValueError("Invalid transfer reader checkpoint")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, bundle["seed"], blind=bundle["blind"])
        model.load_state_dict(bundle["state"], strict=True)
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite transfer reader weights")
    return model.eval()
