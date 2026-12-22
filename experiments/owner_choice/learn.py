"""Fit and freeze readers of one English sentence. See TRAINING.md."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
import sys

import torch
from torch import nn
from torch.nn import functional as F


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "results" / "choice-readers"
ARMS = ("words", "shape")
SEEDS = (11, 23, 47)
INTENTS = ("capacity", "other", "ask", "reply", "decline")
ROLES = ("owner", "container", "item", "number")
DECLINE = ("decline", None, None, None, None)
PAD, UNKNOWN, COUNT, NULL = range(4)
WIDTH = 32


def tokenize(line):
    return re.findall(r"[^\W\d_]+|\d+|[^\w\s]", line.replace("’", "'"))


def encode(tokens, vocab, arm):
    """Position zero represents a missing role. Neither arm sees count identity."""
    if arm not in ARMS or len(tokens) >= WIDTH:
        raise ValueError("Invalid reader arm or sentence length")
    ids, features = [NULL], [(0, 0)]
    for token in tokens:
        word = token.lower()
        idx = COUNT if token.isdecimal() else vocab.get(word, UNKNOWN)
        ids.append(UNKNOWN if arm == "shape" and token.isalpha() else idx)
        features.append((int(token[0].isupper()), int(word.endswith("s"))))
    pad = WIDTH - len(ids)
    return tuple(ids + [PAD]*pad), tuple(features + [(0, 0)]*pad)


class Reader(nn.Module):
    def __init__(self, vocab, arm):
        super().__init__()
        self.vocab, self.arm = vocab, arm
        self.embedding = nn.Embedding(len(vocab)+4, 16, padding_idx=PAD)
        self.gru = nn.GRU(18, 24, bidirectional=True, batch_first=True)
        self.intent = nn.Linear(96, len(INTENTS))
        self.pointer = nn.Linear(48, len(ROLES))

    def forward(self, ids, features):
        x = torch.cat((self.embedding(ids), features.float()), -1)
        h = self.gru(x)[0]
        pad = ids.eq(PAD).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                          h.masked_fill(pad, 0).sum(1) / (~pad).sum(1)), -1)
        return self.intent(pool), self.pointer(h).masked_fill(pad, -1e4)


@torch.inference_mode()
def predict(model, line):
    tokens = tokenize(line)
    if not tokens or len(tokens) >= WIDTH:
        return DECLINE
    inputs = encode(tokens, model.vocab, model.arm)
    scores, pointers = model(*(torch.tensor([v]) for v in inputs))
    if not (scores.isfinite().all() and pointers.isfinite().all()):
        return DECLINE
    intent = INTENTS[scores[0].argmax().item()]
    pos = pointers[0].argmax(0).tolist()
    evidence = intent in ("capacity", "other")
    if intent == "decline" or sum(t.isdecimal() for t in tokens) != int(evidence):
        return DECLINE
    present = [i for i in pos if i]
    if len(set(present)) != len(present):
        return DECLINE
    owner, box, item, count = (tokens[i-1].lower() if i else None for i in pos)
    if any(t and not t.isalpha() for t in (owner, box, item)):
        return DECLINE
    if evidence and not (owner and count and count.isdecimal()):
        return DECLINE
    if not evidence and count:
        return DECLINE
    if (bool(box), bool(item)) != (intent != "reply",)*2:
        return DECLINE
    return intent, owner, box, item, int(count) if count else None


def save(model, seed):
    path = DIRECTORY / f"{model.arm}-{seed}.pt"
    with path.open("xb") as f:
        torch.save(dict(version=1, arm=model.arm, seed=seed, intents=INTENTS, roles=ROLES,
                        vocab=model.vocab, state=model.state_dict()), f)
    return path


def load(arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown reader")
    d = torch.load(DIRECTORY / f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (d["version"], d["arm"], d["seed"], d["intents"], d["roles"]) != (1, arm, seed, INTENTS, ROLES):
        raise ValueError("Unexpected choice reader schema")
    net = Reader(d["vocab"], arm)
    net.load_state_dict(d["state"])
    return net.eval().requires_grad_(False)


def examples():
    """Training only. Older training modules use imports relative to experiments/."""
    sys.path.insert(0, str(ROOT))
    try:
        from train_owners import clause, question
    finally:
        sys.path.pop(0)

    rng = Random(13672)
    pick = rng.choice
    rows = []

    def add(line, label, owned, nouns=True):
        tokens = tokenize(line)
        folded = [t.lower() for t in tokens]
        markers = ("riva" if owned else None, "ziv" if nouns else None,
                   "pebs" if nouns else None, "7" if label in INTENTS[:2] else None)
        if any(m and folded.count(m) != 1 for m in markers):
            raise ValueError(f"Bad supervision {line}")
        positions = [folded.index(m)+1 if m else 0 for m in markers]
        rows.append((tokens, (INTENTS.index(label), *positions)))

    for _ in range(3600):
        subject = pick(("Riva's ziv",)*6 + ("the ziv owned by Riva", "the ziv belonging to Riva",
                       "the ziv that Riva owns", "the ziv of Riva", "the ziv for Riva",
                       "the ziv Riva uses", "Riva's own ziv", "the ziv that belongs to Riva"))
        pre = pick(("",)*6 + ("here, ", "in our shop, ", "at work, ", "for this round, ",
                              "in the workshop, ", "according to my notes, "))
        end = pick((".", ".", ".", "!", ""))
        initial = rng.random() < .85
        lower = rng.random() < .15
        a = "7 pebs"
        s = subject
        if rng.random() < .5:
            yes, no = pick((
                (f"{s} can hold {a}", f"{s} once held {a}"),
                (f"{s} can store {a}", f"{s} did store {a}"),
                (f"{s} fits {a}", f"{s} contains {a}"),
                (f"{s} holds {a} maximum", f"{s} holds {a} today"),
                (f"{s} holds at most {a}", f"{s} holds exactly {a} now"),
                (f"the capacity of {s} is {a}", f"the inventory of {s} is {a}"),
                (f"the limit for {s} is {a}", f"the price for {s} is {a}"),
                (f"{a} will fit in {s}", f"{a} now sit in {s}"),
                (f"{a} fit in {s}", f"{a} are in {s}"),
                (f"{a} is the maximum for {s}", f"{a} is the count for {s}"),
                (f"you can put {a} in {s}", f"you just put {a} in {s}"),
                (f"{s} is limited to {a}", f"{s} is packed with {a}"),
                (f"{s} has space for {a}", f"{s} has arrived with {a}"),
            ))
        else:
            yes = pick((clause(pick, s),)*3 + (
                f"{s} can hold a maximum of {a}", f"{s} has a maximum capacity of {a}",
                f"at most {a} fit inside {s}", f"the most {s} can hold is {a}",
                f"when full, {s} holds {a}", f"{s} will hold no more than {a}",
                f"{s} has capacity for {a}", f"{s} holds {a} at most",
                f"the maximum number of pebs that fit in {s} is 7"))
            no = pick((f"{s} has {a} in it", f"{s} already holds {a}", f"{s} contains {a} right now",
                       f"{s} holds {a} at the moment", f"{s} currently stores {a}",
                       f"there are {a} inside {s}", f"today {s} has {a}",
                       f"we counted {a} in {s}", f"we bought {a} for {s}",
                       f"i put {a} into {s}", f"someone placed {a} beside {s}",
                       f"{s} came with {a}", f"{s} cost {a}", f"{s} was sold for {a}",
                       f"{a} were bought for {s}", f"{a} fell out of {s}",
                       f"i paid {a} for {s}", f"{s} was delivered with {a}",
                       f"we counted 7 of the pebs next to {s}", f"{s} has a label showing {a}",
                       f"the number of pebs near {s} is 7", f"{s} contains exactly {a}"))
        for text, label in ((yes, "capacity"), (no, "other")):
            line = pre+text+end
            if initial:
                line = line[0].upper()+line[1:]
            add(line.lower() if lower else line, label, True)

        owned = rng.random() < .5
        q = s if owned else pick(("the ziv",)*4 + ("a ziv", "that ziv", "this ziv", "one ziv"))
        ask = pick((question(pick, q),)*3 + (
            f"what is the maximum number of pebs {q} can hold",
            f"how many pebs fit in {q} at most", f"how many pebs does {q} take when full",
            f"what is {q}'s capacity in pebs", f"how many pebs can fit inside {q}",
            f"how many pebs can {q} hold at once", f"for {q}, what is the limit in pebs",
            f"what is the most pebs that will fit in {q}"))
        ask = pick(("",)*4 + ("please tell me ", "so, ", "remind me, ", "now ")) + ask + "?"
        add(ask[0].upper()+ask[1:] if initial else ask, "ask", owned)
        if rng.random() < .4:
            answer = pick(("Riva", "Riva's", "I mean Riva", "Riva, please", "Riva's one",
                           "The one belonging to Riva", "I meant Riva's", "Riva please",
                           "The one Riva owns", "For Riva", "Riva's ziv", "I meant Riva"))
            add((answer.lower() if lower else answer) + end, "reply", True, False)
        if rng.random() < .15:
            add(pick(("Neither", "Either", "I don't know", "Both", "No one", "Not sure"))+end,
                "reply", False, False)
        if rng.random() < .25:
            add(pick(("I like the weather", "Let's change the subject", "We ate lunch",
                      "What time is it?", "Thanks for your help", "The sun is out",
                      "The door is open", "There are 7 of us", "I found 7 coins"))+end,
                "decline", False, False)
    return rows


def prepare(rows, vocab, arm):
    encoded = []
    labels = {}
    for tokens, target in rows:
        key = encode(tokens, vocab, arm)
        encoded.append((*key, target))
        labels.setdefault(key, set()).add(target)
    conflicts = sum(len(group) > 1 for group in labels.values())
    if arm == "words" and conflicts:
        raise ValueError("Conflicting full training supervision")
    collisions = sum({0, 1} <= {t[0] for t in group} for group in labels.values())
    return [torch.tensor(col) for col in zip(*encoded, strict=True)], collisions


def fit(vocab, arm, seed, data):
    torch.manual_seed(seed)
    model = Reader(vocab, arm)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.005)
    ids, features, y = data
    for _ in range(8):
        for subset in torch.randperm(len(ids)).split(192):
            x = ids[subset]
            drop = torch.rand(x.shape) < .1
            x = x.masked_fill((x > NULL) & drop, UNKNOWN)
            scores, pointers = model(x, features[subset])
            loss = F.cross_entropy(scores, y[subset, 0]) + F.cross_entropy(pointers, y[subset, 1:])
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 2.)
            optimizer.step()
    return model


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    report = DIRECTORY.parent / "choice_training.json"
    if report.exists() or any(DIRECTORY.glob("*.pt")):
        raise FileExistsError("Refusing to overwrite training output")
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    rows = examples()
    hidden = {"ziv", "pebs", "riva"}
    words = {t.lower() for tokens, _ in rows for t in tokens if not t.isdecimal()} - hidden
    vocab = {w: i for i, w in enumerate(sorted(words), 4)}
    manifest = dict(
        torch=torch.__version__, python=sys.version.split()[0],
        sources_sha256={p.name: sha256(p.read_bytes()).hexdigest()
                        for p in (Path(__file__), ROOT / "train_owners.py")},
        training_sha256=sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
        draws=Counter(INTENTS[y[0]] for _, y in rows),
        training_statement_collisions={}, checkpoints={})
    for arm in ARMS:
        data, collisions = prepare(rows, vocab, arm)
        manifest["training_statement_collisions"][arm] = collisions
        for seed in SEEDS:
            model = fit(vocab, arm, seed, data)
            path = save(model, seed)
            info = dict(parameters=sum(p.numel() for p in model.parameters()),
                        sha256=sha256(path.read_bytes()).hexdigest())
            manifest["checkpoints"][path.name] = info
            print(path.name, info, flush=True)
    with report.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(manifest, sort_keys=True, indent=2), file=f)


if __name__ == "__main__":
    main()
