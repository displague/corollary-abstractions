"""Point into role-tagged history. No generation, lexical tests or external services."""

from collections import Counter
from dataclasses import dataclass
import math
from pathlib import Path
import re
import unicodedata

import torch
from torch import nn

SEEDS = (11, 23, 47)
DIRECTORY = Path(__file__).parent / "results" / "reference-context"
BASIC = DIRECTORY.with_name("reference-basic")
LINKED = DIRECTORY.with_name("reference-window")
DISCOURSE = DIRECTORY.with_name("reference-history")
SUBJECTS = ("user", "assistant", "third")
SCOPES = ("reported", "hypothetical")
LIMIT = 8
WIDTH = 40


@dataclass(frozen=True)
class Reading:
    index: int
    subject: str
    scope: str


def words(line, width=WIDTH):
    return tuple(re.findall(r"[^\W_]+|[^\w\s]", unicodedata.normalize("NFKC", line).casefold()
                            .replace("’", "'")))[:width]


def vocabulary(scenes):
    counts = Counter()
    n = 0
    for scene in scenes:
        for _, line in (*scene.history, ("user", scene.query)):
            counts.update(set(words(line)))
            n += 1
    return {w: (i+2, min(1., math.log((1+n)/(1+counts[w])) / 6))
            for i, w in enumerate(sorted(counts))}


def encode(history, query, vocab, *, hide_channel=False, unordered=False):
    """Slot zero is the query and also the no-match output.

    Match surfaces BEFORE looking up word IDs, including unseen words.
    All address features depend on the observed text or channel alone.
    """
    if len(history) > LIMIT or any(who not in SUBJECTS[:2] for who, _ in history):
        raise ValueError("Expected at most eight user/assistant utterances")
    token = [words(text) for _, text in (("user", query), *history)]
    if unordered:
        token = [tuple(sorted(row)) for row in token]
    channels = [0] + [int(who == "assistant" and not hide_channel) for who, _ in history]
    ids, features = [], []
    q = set(token[0])
    frequency = Counter(w for row in token[1:] for w in set(row))
    for j, row in enumerate(token):
        shared = set(row) & q
        strengths = [vocab.get(w, (1, 1.))[1] for w in sorted(shared)]
        unique = [vocab.get(w, (1, 1.))[1] for w in sorted(shared) if frequency[w] == 1]
        features.append((max(strengths, default=0.), sum(s*s for s in strengths),
                         max(unique, default=0.), sum(s*s for s in unique),
                         (len(history)-j)/LIMIT, len(row)/WIDTH))
        ids.append([vocab.get(w, (1, 1.))[0] for w in row] + [0]*(WIDTH-len(row)))
    missing = LIMIT-len(history)
    return (ids + [[0]*WIDTH]*missing, channels + [0]*missing,
            features + [(0.,)*6]*missing, [True]*len(ids)+[False]*missing)


def tensorize(rows):
    return tuple(torch.tensor(x) for x in zip(*rows, strict=True))


class Reader(nn.Module):
    def __init__(self, vocab, *, linked=False, discourse=False):
        super().__init__()
        self.vocab = vocab
        self.embedding = nn.Embedding(len(vocab)+2, 24, padding_idx=0)
        self.encoder = nn.GRU(24, 24, bidirectional=True, batch_first=True)
        # Attend separately to perspective and modality.
        self.focus = nn.Linear(48, 2)
        self.actor = nn.Linear(48, 3)
        self.scope = nn.Linear(48, 2)
        self.requested = nn.Linear(48, 4)
        self.mood = nn.Linear(48, 3)
        self.recall = nn.Linear(96, 2)
        self.author = nn.Linear(48, 3)
        self.linked = linked
        self.discourse = discourse
        if discourse:
            self.world = nn.GRU(48, 16, batch_first=True)
            self.modality = nn.Linear(16, 2)
            self.form = nn.Linear(96, 8)
            self.memory = nn.GRU(21, 24, batch_first=True)
            self.delta = nn.Linear(24, 1)
        if linked:
            self.context = nn.Sequential(nn.Linear(144, 24), nn.Tanh(), nn.Linear(24, 2))
        self.evidence = nn.Sequential(nn.Linear(25 if linked else 13, 24), nn.Tanh(), nn.Linear(24, 1))
        self.no_match = nn.Linear(2, 1)

    def forward(self, ids, channel, features, mask, *, disconnect=False):
        batch, size, width = ids.shape
        seq = ids.reshape(-1, width)
        h, _ = self.encoder(self.embedding(seq))
        weights = self.focus(h).masked_fill((seq == 0).unsqueeze(-1), -1e4).softmax(1)
        a, s = (weights.transpose(1, 2) @ h).reshape(batch, size, 2, 48).unbind(2)
        actor, scope = self.actor(a[:, 1:]), self.scope(s[:, 1:])
        evidence = features[:, 1:]
        def carry(cell, sequence):
            # Reset ablation makes each utterance a separate sequence.
            if disconnect:
                x = sequence.flatten(0, 1).unsqueeze(1)
                return cell(x)[0].reshape(batch, size-1, -1)
            return cell(sequence)[0]

        if self.discourse:
            scope = scope + self.modality(carry(self.world, s[:, 1:]))
        if self.linked:
            def context(x):
                # No query, future statements or wraparound at the start.
                earlier = torch.zeros_like(x) if disconnect else x
                padded = nn.functional.pad(earlier, (0, 0, 2, 0))
                return torch.cat((x, padded[:, 1:-1], padded[:, :-2]), -1)

            scope = scope + self.context(context(s[:, 1:]))
            evidence = context(evidence)
        wanted, mood = self.requested(a[:, 0]), self.mood(s[:, 0])
        recall = self.recall(torch.cat((a[:, 0], s[:, 0]), -1))
        speaker = self.author(a[:, 0])
        channels = speaker.softmax(-1)
        # The classifier predicts speaker / listener / other. Swapping
        # channels changes the coordinates, not the meaning of "speaker".
        absolute = torch.where(channel[:, 1:, None].bool(), actor[..., [1, 0, 2]], actor)
        qa, qs = wanted.softmax(-1), mood.softmax(-1)
        same = (qa[:, None, :3] * absolute.softmax(-1)).sum(-1)
        same_scope = (qs[:, None, :2] * scope.softmax(-1)).sum(-1)
        present = recall.softmax(-1)[:, 1]
        relation = torch.stack((same, same_scope, qa[:, 3, None].expand_as(same),
                                qs[:, 2, None].expand_as(same),
                                present[:, None].expand_as(same),
                                channels.gather(1, channel[:, 1:]),
                                channels[:, 2, None].expand_as(same)), -1)
        evidence = torch.cat((evidence, relation), -1)
        score = self.evidence(evidence).squeeze(-1)
        if self.discourse:
            form = self.form(torch.cat((a[:, 1:], s[:, 1:]), -1)).tanh()
            memory = carry(self.memory, torch.cat((evidence, form), -1))
            score = score + self.delta(memory).squeeze(-1)
        logits = torch.cat((self.no_match(recall.softmax(-1)), score), 1)
        return logits.masked_fill(~mask, -1e4), absolute, scope, actor, wanted, mood, recall, speaker

    @torch.inference_mode()
    def infer(self, batch, *, disconnect=False):
        source, actor, scope = self(*batch, disconnect=disconnect)[:3]
        return list(zip((source.argmax(-1)-1).tolist(), actor.argmax(-1).tolist(),
                        scope.argmax(-1).tolist(), source.softmax(-1).amax(-1).tolist()))


def read(row, index=None):
    choice, actors, scopes, _ = row
    i = choice if index is None else index
    return None if i < 0 else Reading(i, SUBJECTS[actors[i]], SCOPES[scopes[i]])


def agree(rows):
    proposals = [read(row) for row in rows]
    if (len(rows) == len(SEEDS) and len(set(proposals)) == 1
            and min(row[3] for row in rows) >= .70):
        return proposals[0]
    return None


def load(directory, seed):
    checkpoint = torch.load(directory / f"reference-{seed}.pt", map_location="cpu", weights_only=True)
    reader = Reader(checkpoint["vocab"], linked="context.0.weight" in checkpoint["state"],
                    discourse="world.weight_ih_l0" in checkpoint["state"])
    reader.load_state_dict(checkpoint["state"])
    return reader.eval()


def propose(models, history, query):
    batch = tensorize([encode(history, query, models[0].vocab)])
    return agree([model.infer(batch)[0] for model in models])
