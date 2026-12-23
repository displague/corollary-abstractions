"""Tiny action and owner pointers for an active proportional problem."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from time import perf_counter

import torch
from torch import nn


SEEDS = (11, 23, 47)
ARMS = ("ordered", "blind")
ACTIONS = ("pass", "unclear", "allocate", "revise", "ask_user", "ask_assistant", "ask_whole")
LINKS = ("ignore", "user", "assistant", "focus")
# Training ablation only. No pronoun or action lexicon is used at inference in ordered.
PERSON = frozenset("i me my mine myself you your yours yourself".split())
WIDTH = 40
FORMAT = "portion-actions-v1"
EPOCHS = 12


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def tokens(raw, source, output):
    from quantity_literals import NUM, LEXICON
    words = re.findall(r"\d+|[^\W\d_]+", raw.casefold())
    units = {source.casefold(): "<source>", output.casefold(): "<output>"}
    if (not 1 <= len(words) <= WIDTH or len(units) != 2 or not all(w.isalpha() for w in units)):
        return ()
    return tuple(NUM if w.isdecimal() or w in LEXICON else units.get(w, w) for w in words)


def encode(seq, vocab, arm):
    if arm not in ARMS or not 1 <= len(seq) <= WIDTH:
        raise ValueError("Invalid input")
    return [vocab.get("<person>" if arm == "blind" and w in PERSON else w, 1)
            for w in seq]+[0]*(WIDTH-len(seq))


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.embed = nn.Embedding(len(vocab)+2, 24, padding_idx=0)
        self.local = nn.Conv1d(24, 40, 5, padding=2)
        self.near = nn.Conv1d(40, 40, 5, padding=2)
        self.far = nn.Conv1d(40, 40, 5, padding=4, dilation=2)
        self.action = nn.Linear(40, len(ACTIONS))
        self.roles = nn.Linear(40, len(LINKS))

    def forward(self, ids):
        mask = ids.ne(0).unsqueeze(1)
        x = self.embed(ids).transpose(1, 2)
        h = self.local(x).relu()*mask
        h = (self.near(h)+h).relu()*mask
        h = (self.far(h)+h).relu()*mask
        return self.action(h.amax(2)), self.roles(h.transpose(1, 2))


def examples(extra=()):
    from quantity_literals import NUM
    import portion_lessons

    rows = [*portion_lessons.lessons(), *extra]
    cases = []
    for raw, source, output, action, links in rows:
        seq = tokens(raw, source, output)
        if not seq or seq.count(NUM) != len(links):
            raise ValueError("Unaligned labels")
        it = iter(links)
        roles = [LINKS.index(next(it)) if w == NUM else -100 for w in seq]
        cases.append((seq, ACTIONS.index(action), roles+[-100]*(WIDTH-len(seq))))
    counts = Counter(w for seq, _, _ in cases for w in seq)
    words = sorted({w for w, n in counts.items() if n >= 5} | {"<person>"})
    return {w: i for i, w in enumerate(words, 2)}, cases, digest(rows)


def data(vocab, cases, arm):
    rows = [(encode(seq, vocab, arm), y, roles) for seq, y, roles in cases]
    labels = defaultdict(Counter)
    for ids, y, roles in rows:
        labels[tuple(ids)][y, tuple(roles)] += 1
    forced = sum(v.total()-max(v.values()) for v in labels.values())
    return tuple(torch.tensor(part) for part in zip(*rows)), dict(
        inputs=digest(rows), distinct=len(labels), forced=forced)


def train_model(rows, vocab, seed, *, reader=Reader):
    torch.manual_seed(seed)
    net = reader(vocab)
    initial = sha256(b"".join(p.detach().numpy().tobytes() for p in net.parameters())).hexdigest()
    opt = torch.optim.AdamW(net.parameters(), lr=.005)
    ce = nn.CrossEntropyLoss()
    x, y, tags = rows
    for epoch in range(EPOCHS):
        for ix in torch.randperm(len(x)).split(128):
            batch = x[ix]
            # Random unknowns regularize vocabulary without hiding amounts or units.
            drop = torch.rand(batch.shape) < .07
            hide = (drop & batch.gt(1) & batch.ne(vocab["<source>"]) & batch.ne(vocab["<output>"])
                    & batch.ne(vocab["<num>"]))
            batch = batch.masked_fill(hide, 1)
            actions, roles = net(batch)
            loss = ce(actions, y[ix])
            if tags[ix].ne(-100).any():
                loss = loss+ce(roles.flatten(0, 1), tags[ix].flatten())
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
    return net.eval().requires_grad_(False), initial


def train(folder, extra=()):
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    vocab, cases, source = examples(extra)
    return train_panels(folder, vocab, cases, source, start)


def train_panels(folder, vocab, cases, source, start, *, repeat=None):
    """Optionally include a budget-matched panel using earlier training examples."""
    if repeat is not None and len(cases) != len(repeat):
        raise ValueError("Unmatched lesson counts")
    receipt = dict(training=source, rows=len(cases), words=len(vocab), vocab=digest(vocab),
                   torch=str(torch.__version__), epochs=EPOCHS, weights={}, data={})
    for arm in (*ARMS, "repeat") if repeat is not None else ARMS:
        rows, audit = data(vocab, repeat, "ordered") if arm == "repeat" else data(vocab, cases, arm)
        receipt["data"][arm] = audit
        for seed in SEEDS:
            name = f"{arm}-{seed}"
            t = perf_counter()
            model, initial = train_model(rows, vocab, seed)
            if arm != "ordered" and initial != receipt["weights"][f"ordered-{seed}"]["initial"]:
                raise ValueError("Changed starting state")
            path = folder/(name+".pt")
            with path.open("xb") as stream:
                torch.save(dict(format=FORMAT, arm=arm, seed=seed, vocab=vocab,
                                state=model.state_dict()), stream)
            raw = path.read_bytes()
            receipt["weights"][name] = dict(initial=initial, bytes=len(raw),
                parameters=sum(p.numel() for p in model.parameters()), sha256=sha256(raw).hexdigest(),
                seconds=round(perf_counter()-t, 5))
            print(name, file=sys.stderr, flush=True)
    return dict(**receipt, seconds=round(perf_counter()-start, 5))


def load(folder, record, *, include_repeat=False, arms=ARMS, reader=Reader, version=FORMAT):
    arms = (*arms, "repeat") if include_repeat else arms
    roster = {f"{arm}-{seed}" for arm in arms for seed in SEEDS}
    if (folder.is_symlink() or set(record["weights"]) != roster
            or {p.name for p in folder.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Changed reader roster")
    result = {}
    for name in sorted(roster):
        f = folder/(name+".pt")
        if f.is_symlink() or not f.is_file() or f.stat().st_nlink != 1:
            raise ValueError("Invalid model file")
        b = f.read_bytes()
        spec = record["weights"][name]
        if len(b) != spec["bytes"] or sha256(b).hexdigest() != spec["sha256"]:
            raise ValueError("Different reader checkpoint")
        item = torch.load(BytesIO(b), weights_only=True, map_location="cpu")
        if (item["format"] != version or name != f'{item["arm"]}-{item["seed"]}'
                or digest(item["vocab"]) != record["vocab"]):
            raise ValueError("Invalid reader")
        net = reader(item["vocab"])
        net.load_state_dict(item["state"])
        if sum(p.numel() for p in net.parameters()) != spec["parameters"]:
            raise ValueError("Changed architecture")
        result[name] = net.eval().requires_grad_(False)
    return result


if __name__ == "__main__":
    from owner_choice import plain
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
