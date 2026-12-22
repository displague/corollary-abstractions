"""ADR 0067. A pluggable target reader with two independently switchable input signals."""

from hashlib import sha256
from pathlib import Path

import torch
from torch import nn

import concept_reader
from quantity_target import LABELS, SEEDS, THRESHOLD, Panel, Refine, encode as original

DIRECTORY = Path(__file__).parent/"results"/"label-readers"
ARMS = ("baseline", "repeat", "english", "both")
LEXICAL = ("english", "both")
REPEATED = ("repeat", "both")


def encode(tokens, vocab, arm, english):
    """Equality within one utterance, without a lexicon of signal phrases."""
    if arm not in ARMS:
        raise ValueError("Unknown label reader")
    ids = original(tokens, vocab, "matched")
    out = []
    for i, word in enumerate(tokens):
        lexical = arm in LEXICAL and ids[i] != 2
        repeat = arm in REPEATED and ids[i] != 2
        out.append((ids[i], english.get(word, 0) if lexical else 0,
                    int(repeat and word in tokens[:i]), int(repeat and word in tokens[i+1:])))
    return tuple(out)+((0, 0, 0, 0),)*(len(ids)-len(out))


class Reader(nn.Module):
    def __init__(self, vocab, arm, english, table):
        super().__init__()
        if arm not in ARMS:
            raise ValueError("Unknown label reader")
        if (not isinstance(english, dict)
                or any(type(k) is not str or type(v) is not int for k, v in english.items())
                or table.shape != (len(english)+4, 24) or not table.is_floating_point()
                or not torch.isfinite(table).all()
                or sorted(english.values()) != list(range(4, 4+len(english)))):
            raise ValueError("Invalid replay embedding")
        self.vocab, self.arm = vocab, arm
        self.english = english if arm in LEXICAL else {}
        frozen = table.detach().float().clone() if arm in LEXICAL else torch.zeros(4, 24)
        frozen[0].zero_()
        self.register_buffer("external", frozen, persistent=False)
        self.words = nn.Embedding(len(vocab)+3, 32, padding_idx=0)
        self.gru = nn.GRU(58, 40, bidirectional=True, batch_first=True)
        self.intent = nn.Sequential(nn.Linear(160, 48), nn.Tanh(), nn.Linear(48, len(LABELS)))

    def forward(self, features):
        ids = features[:, :, 0]
        x = torch.cat((self.words(ids), self.external[features[:, :, 1]], features[:, :, 2:].float()), -1)
        h = self.gru(x)[0]
        pad = ids.eq(0).unsqueeze(-1)
        summary = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                             h.masked_fill(pad, 0).sum(1)/(~pad).sum(1).clamp_min(1)), -1)
        return self.intent(summary)

    @torch.inference_mode()
    def classify(self, turn):
        logits = self(torch.tensor([encode(turn.tokens, self.vocab, self.arm, self.english)]))
        if (not isinstance(logits, torch.Tensor) or logits.shape != (1, len(LABELS))
                or not logits.is_floating_point() or not torch.isfinite(logits).all()):
            raise ValueError("Invalid label scores")
        prob, index = logits[0].softmax(0).max(0)
        if prob >= THRESHOLD:
            return LABELS[index.item()]


def replay(root, arm, seed):
    if arm not in LEXICAL:
        return {}, torch.zeros(4, 24), None
    folder = root/concept_reader.DIRECTORY.name
    checksum = sha256((folder/f"replay-{seed}.pt").read_bytes()).hexdigest()
    earlier = concept_reader.load(folder, "replay", seed)
    return earlier.vocab, earlier.lexicon.weight.detach(), checksum


def load(directory, arm, seed, *, expected=None, vocabulary=None, replay_root=DIRECTORY.parent):
    checkpoint = torch.load(directory/f"{arm}-{seed}.pt", weights_only=True, map_location="cpu")
    english, table, digest = replay(replay_root, arm, seed)
    if ((checkpoint["version"], checkpoint["arm"], checkpoint["seed"], checkpoint["labels"],
         checkpoint["replay"]) != (1, arm, seed, LABELS, digest)
            or (expected is not None and checkpoint["examples"] != expected)):
        raise ValueError("Incompatible label checkpoint")
    vocab = checkpoint["vocab"]
    if (not isinstance(vocab, dict) or not vocab or (vocabulary is not None and vocabulary != vocab) or
            any(type(k) is not str or type(v) is not int for k, v in vocab.items()) or
            sorted(vocab.values()) != list(range(3, len(vocab)+3))):
        raise ValueError("Invalid training vocabulary")
    model = Reader(vocab, arm, english, table)
    model.load_state_dict(checkpoint["state"])
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite parameters")
    return model.eval()


def register(registry, root, owner, *, expected=None, vocabulary=None):
    for arm in ARMS:
        def create(arm=arm):
            fits = Panel(load(root/DIRECTORY.name, arm, s, replay_root=root, vocabulary=vocabulary,
                              expected=expected[arm] if expected else None)
                         for s in SEEDS)
            return Refine(owner, fits)
        registry.register("owners", 1, "label-"+arm, create)
