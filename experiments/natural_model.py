"""Learn which changes belong to the live scenario, from anonymous cues only."""

from __future__ import annotations

from pathlib import Path
import random

import torch
from torch import nn
from torch.nn.functional import cross_entropy

CUES = "PAD Q T F S P G HOLD FIX NOT DROP INSTEAD BUT AND IF ASK BE AUX PREP I CHANGE CORRECT SEP OTHER"
ID = {cue: i for i, cue in enumerate(CUES.split())}
OPS = frozenset(("F", "S", "P", "G"))
WEIGHTS = Path(__file__).parent / "results" / "natural_reader_v2.pt"
SEEDS = (11, 23, 47)


class Binder(nn.Module):
    """Point each change token at an input or null. No output vocabulary."""

    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(len(ID), 16, padding_idx=0)
        self.encoder = nn.GRU(16, 40, bidirectional=True, batch_first=True)
        self.verb = nn.Linear(80, 32)
        self.noun = nn.Linear(80, 32)
        self.skip = nn.Linear(80, 1)

    def forward(self, x):
        h, _ = self.encoder(self.embedding(x))
        positions = torch.arange(x.size(1), device=x.device)
        distance = (positions[:, None] - positions).abs()
        pairs = self.verb(h) @ self.noun(h).transpose(1, 2) / (32 ** .5)
        pairs = (pairs - distance).masked_fill((x != ID["Q"])[:, None], -1e4)
        return torch.cat([self.skip(h), pairs], dim=-1)

    @torch.inference_mode()
    def bind(self, tokens):
        pointers = self(torch.tensor([[ID[t] for t in tokens]]))[0].argmax(-1).tolist()
        return {i: pointers[i] - 1 for i, t in enumerate(tokens) if t in OPS and pointers[i]}


# Uppercase X,Y identify the arguments in the *annotations*. The network
# sees Q in both positions. Lowercase operators are excluded alternatives.
CLAUSES = (
    "F X", "G X", "I F X", "I AUX F X", "I P X", "I BE G X",
    "X S", "X BE P", "X AUX BE P", "X P", "X AUX F", "X BE G",
    "F PREP X", "X BE F", "X CHANGE PREP S", "F PREP PREP X",
    "F PREP X", "X PREP S", "X BE CHANGE F", "F BE X",
)
FRAMES = (
    "ASK CHANGE PREP T IF _", "ASK AUX T CHANGE IF _", "ASK T IF _",
    "ASK AUX _ CHANGE T", "ASK CHANGE AUX _ AUX PREP T", "PREP T SEP _",
    "IF _ SEP ASK CHANGE PREP T", "IF _ ASK AUX T CHANGE",
    "_ SEP ASK CHANGE PREP T", "I AUX ASK ASK T CHANGE IF _",
    "IF _ SEP ASK T", "T SEP _", "_ SEP T", "IF _", "_",
)
HOLD = ("HOLD Q FIX", "Q HOLD FIX", "Q BE FIX", "FIX Q", "Q FIX", "HOLD Q", "HOLD FIX Q")


def sample(rng):
    pick = rng.choice
    a = pick(CLAUSES)
    b = " ".join("Y" if t == "X" else t for t in pick(CLAUSES).split())
    negative = " ".join(t.lower() if t in OPS else "Q" if t == "Y" else t for t in b.split())
    held = pick(HOLD)
    join = pick(("AND", "BUT", "SEP", "SEP AND", "SEP BUT", "AND", ""))
    form = pick((
        a, a, a, f"{a} {join} {b}", f"{a} AND {b}", f"{b} SEP {a}",
        f"{held} {join} {a}", f"{a} {join} {held}",
        f"INSTEAD {negative} SEP {a}", f"{a} INSTEAD {negative}",
        f"DROP {negative} SEP {a}", f"{a} SEP DROP {negative}",
        f"NOT {negative} BUT {a}", f"{a} BUT NOT {negative}",
        f"{a} SEP NOT {negative}", f"{negative} SEP CORRECT {a}",
        f"{negative} BUT CORRECT {a}", f"{negative} SEP DROP SEP {a}",
        f"NOT Q SEP {a}", f"{a} SEP NOT Q", f"{a} INSTEAD Q",
        f"{a} SEP {held} INSTEAD {negative}",
        f"DROP {negative} SEP {held} AND {a}",
        f"{a} AND {held} SEP NOT {negative}",
        f"Q AUX NOT f AND {a}", f"{a} SEP Q BE NOT p",
        f"Q BE NOT p SEP {a}", f"{a} SEP NOT Q BUT FIX Q",
        f"I AUX NOT {negative} SEP I {a}", f"{a} INSTEAD g",
        f"{a} SEP NOT f", f"{a} SEP DROP PREP {negative}",
        f"{a} SEP {held} SEP DROP PREP {negative}", f"{a} BUT NOT {negative} AND {held}",
        f"{negative} SEP I CORRECT {a}", f"{a} AND {b}",
    ))
    annotated = []
    for token in pick(FRAMES).replace("_", form).split():
        if rng.random() < .25:
            annotated.append(pick(("BE", "PREP", "I", "AUX", "PREP", "CHANGE")))
        if token == "SEP" and rng.random() < .2:
            continue
        annotated.append(token)
    targets = iter(i for i, t in enumerate(annotated) if t in ("X", "Y"))
    labels, tokens = [], []
    for t in annotated:
        labels.append(next(targets) + 1 if t in OPS else 0 if t.upper() in OPS else -100)
        tokens.append("Q" if t in ("X", "Y") else t.upper())
    return tuple(tokens), tuple(labels)


def data():
    rng = random.Random(5012)
    rows = {}
    for _ in range(32000):
        tokens, labels = sample(rng)
        if not set(tokens) <= ID.keys():
            raise ValueError(f"invalid training cues: {set(tokens) - ID.keys()}")
        if rows.setdefault(tokens, labels) != labels:
            # Noise can erase a distinction, e.g. the boundary between a
            # held and a changed input. Exclude every reading of that cue row.
            rows[tokens] = None
    return {key: value for key, value in rows.items() if value is not None}


def train(seed, rows, device):
    torch.manual_seed(seed)
    model = Binder().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.005)
    n = max(map(len, rows))
    x = torch.tensor([[ID[t] for t in row] + [0] * (n-len(row)) for row in rows], device=device)
    y = torch.tensor([list(row) + [-100] * (n-len(row)) for row in rows.values()], device=device)
    for _ in range(7):
        for idx in torch.randperm(len(x), device=device).split(192):
            scores = model(x[idx])
            loss = cross_entropy(scores.transpose(1, 2), y[idx])
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            optimizer.step()
    return model.cpu().eval()


def load(path=WEIGHTS, *, train_missing=True):
    if not path.is_file():
        if not train_missing:
            raise FileNotFoundError(path)
        print("Training the local question reader for first use...", flush=True)
        model = train(SEEDS[0], data(), "cuda" if torch.cuda.is_available() else "cpu")
        path.parent.mkdir(exist_ok=True, parents=True)
        torch.save(model.state_dict(), path)
        return model
    model = Binder()
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.eval()
