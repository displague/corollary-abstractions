"""Small offline withdrawal reader. See docs/DESIGN-follow-up.md."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import torch
from torch import nn

from revision_cues import TAGS, encode, flip, refs

SEEDS = (11, 23, 47)
ROLES = ("a", "b", None)
ID = {t: i+1 for i, t in enumerate(TAGS)}
# Each line authorizes undoing x while retaining the revision to y.
WITHDRAW = (
    "Cancel the change to {x}", "I meant to keep {x} unchanged",
    "{x} should be as before", "Keep only the new {y}",
    "The {x} stays fixed", "Only {y} changes",
    "I didn't change the {x}", "Only the {y} was increased",
    "Leave {x} alone and keep the revised {y}",
    "Forget the increase in {x}", "Can we revert the {x}",
    "Skip the {x} part", "No change to {x}",
    "We changed just {y}", "We kept {x} the same",
    "Undo the {fx}", "Use the original {x}",
    "Keep the {fy} but forget the {fx}", "{x} is still the same",
    "I got the {x} wrong, it should be the same",
    "Scratch {x}, keep the change to {y}",
    "Could we do just the {fy}", "The {x} wasn't changed",
    "Use the old {x} instead", "Take back the {fx} of {x}",
    "What if {x} goes back to normal", "Retain only the {y} increase",
    "The {x} is unchanged. Is the result twice the original",
    "Forget the {fx}. What if {y} is {done_y}",
)
OTHER = (
    "Could you explain the {x}", "Keep the new {x}", "Maybe {x} or {y}",
    "Keep both the same", "Change {x} to half", "Increase {x} by 20 percent",
    "I don't know which one changed", "Revert the {x} and the {y}",
    "Do not undo {x}", "Don't forget the {x}", "Shouldn't {x} be different",
    "Never change {x} or {y}", "What was the original {x}",
    "{x} is wrong", "I don't want {x} {done_x}", "Set {x} to 4 instead",
    "Keep the change to {x}", "Only one changed", "Undo one of those",
    "{x} is unchanged but triple {y}", "Ignore the {x} and halve {y}",
    "Swap the {x} and {y}", "What's the new {x}", "Same {x} and same {y}",
    "Are the {x} and {y} both the same", "Leave out {x} and {y}",
    "Did I change the {x}", "Put the {x} back or the {y}",
    "Can I make {x} the same as {y}", "The {x} isn't the same",
)
PREFIXES = ("", "Sorry, ", "What if ", "Actually I think ", "Can we ", "Wait. ")
SUFFIXES = ("", " please", ". What happens now?", ", after all?")
SOURCES = (("price", "stock"), ("duration", "attendance"), ("sound", "lighting"))


def examples():
    """The inference boundary is the cue tuple. Reject conflicting labels."""
    labels = {}
    for (a, b), prefix, suffix, i in product(SOURCES, PREFIXES, SUFFIXES, range(2)):
        for label, templates in ((i, WITHDRAW), (2, OTHER)):
            for template in templates:
                sentence = template.format(x=(a, b)[i], y=(b, a)[i],
                                           fx=("doubling", "tripling")[i],
                                           fy=("tripling", "doubling")[i],
                                           done_x=("doubled", "tripled")[i],
                                           done_y=("tripled", "doubled")[i])
                seq = encode(prefix + sentence + suffix, {a: 2, b: 3})
                labels.setdefault(seq, set()).add(label)
    return {x: next(iter(values)) for x, values in labels.items() if len(values) == 1}


def _distance(a, b):
    row = list(range(len(b)+1))
    for i, token in enumerate(a, 1):
        prev, row = row, [i]
        for j, other in enumerate(b, 1):
            row.append(min(row[-1]+1, prev[j]+1, prev[j-1]+(token != other)))
    return row[-1]


def nearest(seq, rows):
    if not refs(seq):
        return None
    best, winners = 1000, set()
    for x, label in rows.items():
        if abs(len(x) - len(seq)) > best:
            continue
        d = _distance(seq, x)
        if d < best:
            best, winners = d, {label}
        elif d == best:
            winners.add(label)
    return ROLES[next(iter(winners))] if len(winners) == 1 else None


def batch(rows):
    sequences = [[ID[t] for t in (*row, "end")] for row in rows]
    lengths = torch.tensor(list(map(len, sequences)))
    size = max(map(len, sequences))
    return torch.tensor([s+[0]*(size-len(s)) for s in sequences]), lengths


class Selector(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(len(ID)+1, 8, padding_idx=0)
        self.gru = nn.GRU(8, 16, batch_first=True)
        self.head = nn.Linear(16, 3)

    def forward(self, x, lengths):
        h, _ = self.gru(self.embed(x))
        return self.head(h[torch.arange(len(h)), lengths-1])

    @torch.inference_mode()
    def choose(self, seq):
        if not refs(seq):
            return None
        normal, reverse = self(*batch([seq, flip(seq)])).softmax(-1)
        score, label = ((normal + reverse[[1, 0, 2]]) / 2).max(dim=0)
        return ROLES[label.item()] if score.item() >= .80 else None


def fit(seed, rows):
    torch.manual_seed(seed)
    model = Selector()
    opt = torch.optim.Adam(model.parameters(), lr=.01)
    x, lengths = batch(rows)
    y = torch.tensor(list(rows.values()))
    for _ in range(18):
        for idx in torch.randperm(len(rows)).split(64):
            loss = nn.functional.cross_entropy(model(x[idx], lengths[idx]), y[idx])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
    return model.eval()


def contract(seed, rows):
    code = {file: sha256(Path(__file__).with_name(file).read_text(encoding="utf8").encode()).hexdigest()
            for file in ("revision_cues.py", "revision_model.py")}
    digest = sha256(json.dumps(list(rows.items())).encode()).hexdigest()
    return dict(seed=seed, vocabulary=ID, code=code, data=digest, interface="withdrawal/1")


def load(path, seed, rows):
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload["contract"] != contract(seed, rows):
        raise ValueError("wrong recipe, vocabulary, generation or seed")
    model = Selector()
    model.load_state_dict(payload["state"], strict=True)
    return model.eval()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="new local folder for the three checkpoints")
    folder = parser.parse_args().folder
    torch.set_num_threads(1)
    rows = examples()
    folder.mkdir(parents=True, exist_ok=False)
    for seed in SEEDS:
        model = fit(seed, rows)
        path = folder / f"revision_{seed}.pt"
        with path.open("xb") as fp:
            torch.save(dict(contract=contract(seed, rows), state=model.state_dict()), fp)
        restored = load(path, seed, rows)
        with torch.no_grad():
            inputs = batch(rows)
            if not torch.equal(restored(*inputs), model(*inputs)):
                raise ValueError("CPU reload changed predictions")
        print(seed, len(rows), sum(p.numel() for p in model.parameters()), path.stat().st_size)
