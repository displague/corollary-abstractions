"""Guarded token roles on one statement or one question at a time."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import event_fit as fit
from event_roles import Frame
import typed_request as typed


PIN = "7b7e9021eedbfab7472da148a165ee43b9f9f8015e7c894c31bd6f46e98dc3ce"
BASE = Path(__file__).resolve().parent/"results"


def load(arm, root=BASE/"event-roles"):
    text = (BASE/"event_fit.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN or arm not in fit.ARMS:
        raise ValueError("Changed receipt or unknown arm")
    folder = root/arm
    rows = json.loads(text)[arm]["weights"]
    keys = [f"mention-{seed}" for seed in fit.reader.SEEDS]
    if (set(rows) != set(keys) or folder.is_symlink()
            or {p.name for p in folder.iterdir()} != {k+".pt" for k in keys}):
        raise ValueError("Wrong weight roster")
    panel = []
    for key, seed in zip(keys, fit.reader.SEEDS, strict=True):
        path = folder/(key+".pt")
        record = rows[key]
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError("Expected one regular file")
        raw = path.read_bytes()
        if len(raw) != record["bytes"] or sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError("Unexpected weights")
        model = fit.reader.load(path, seed, False)
        if (sum(p.numel() for p in model.parameters()) != record["parameters"]
                or (panel and panel[0].vocab != model.vocab)):
            raise ValueError("Incompatible fit")
        panel.append(model.requires_grad_(False))
    return tuple(panel)


def frame(tags):
    if tags is None:
        return Frame(ambiguous=True)
    people = [i for i, t in enumerate(tags) if t == 1]
    actions = [i for i, t in enumerate(tags) if t == 2]
    return Frame(people[0] if len(people) == 1 else None,
                 actions[0] if len(actions) == 1 else None, len(people) > 1 or len(actions) > 1)


@dataclass(frozen=True)
class Tagger:
    arm: str
    vocab: dict
    vote: object

    def tags(self, words, mode):
        if not 0 < len(words) < fit.reader.WIDTH:
            return None
        x = fit.prepare(words, mode, self.vocab, self.arm == "lower")
        # The auxiliary presence head never admits or rejects a message.
        votes = [(True, t[1:]) for _, t in self.vote(x)]
        return typed.majority(votes)

    def __call__(self, words, query):
        return frame(self.tags(words, "query" if query else "source"))


def build(arm, library=None):
    panel = load(arm)
    def reference(x):
        return [typed.source.vote(m, x) for m in panel]
    vote = reference if library is None else typed.inventory_panel.qualify(panel, library)
    return Tagger(arm, panel[0].vocab, vote)
