"""Learn a counted-list reading with no category facts in the weights."""
from collections import Counter
from itertools import groupby
from pathlib import Path
from random import Random
import re
import string

import torch
from torch import nn

from quantity_memory import _NUMBERS

DIRECTORY = Path(__file__).resolve().parent/"results/inventory-readers"
SEEDS = (11, 23, 47)
WIDTH = 96
NUM = {w: i for w, i in _NUMBERS.items() if type(i) is int}
TOKEN = re.compile("[a-z]+|[0-9]+|[^ \t\n\r]")
FORMAT = "counted-class-v1"


def number(w):
    return int(w) if w.isdigit() and len(w) <= 8 else NUM.get(w)


def tokens(raw):
    return tuple(TOKEN.findall(raw.lower()))


def generated():
    """Render annotated quantities. Invent the nouns afresh on every use."""
    rng = Random(8801)
    counts = [*NUM, *map(str, range(1, 21)), "a", "an"]
    start = ["I have", "There are", "We own", "I counted", "I've got", "We saw",
             "Here are", "I found", "In my room there are", "On the table are",
             "At home I keep", "The box contains", "I can see", "We bought", ""]
    queries = ["How many # do I have?", "How many # are there?", "How many #?",
               "What is the total number of #?", "Count the #.", "How many # did we see?",
               "In total, how many # do we own?", "How many of these are #?",
               "What's the number of # here?", "How many # altogether?",
               "Can you count the #?", "Give me the total for #."]
    negative = ["I don't have", "I might have", "I heard he has", "Suppose I had",
                "I am missing", "I wish I had", "Perhaps I have", "I don't own"]

    def noun():
        return "".join(rng.choices(string.ascii_lowercase, k=10))

    for i in range(2400):
        words, labels = [], []

        def add(s, kind=0):
            part = tokens(s)
            words.extend(part)
            labels.extend([kind]*len(part))

        kind = i % 6
        add(rng.choice(negative if kind == 0 else start))
        length = rng.randint(2, 13)
        for j in range(length):
            if j:
                add(rng.choice(["and", ", and"]) if j == length-1 else ",")
            add(rng.choice(counts), 1)
            for _ in range(rng.choice((1, 1, 1, 2, 2, 3))):
                add(noun(), 2)
        add(".")
        query = rng.choice(queries) if kind != 1 else rng.choice(
            ["What color are the #?", "How much did the # cost?", "Are the # fresh?",
             "Do you like #?", "How much do the # weigh?", "Where are the #?"])
        before, after = query.split("#")
        add(before)
        for _ in range(rng.choice((1, 1, 2))):
            add(noun(), 3)
        add(after)
        yield tuple(words), int(kind >= 2), labels


def inputs(rows, vocab, blind):
    encoded = []
    for row in rows:
        if not 1 <= len(row) <= WIDTH:
            raise ValueError("Unsupported length")
        encoded.append([1 if number(w) is not None else 2 if blind and w.isalpha()
                        else vocab.get(w, 2) for w in row] + [0]*(WIDTH-len(row)))
    return torch.tensor(encoded)


def decode(words, tags):
    groups, targets = [], []
    if (len(words) != len(tags) or any(t not in range(4) for t in tags)
            or any(w in {"-", "+", "/", "%"} or (w.isdigit() and number(w) is None) for w in words)
            or any(a.isdigit() and b in {".", ","} and c.isdigit()
                   for a, b, c in zip(words, words[1:], words[2:]))):
        return None
    for kind, members in groupby(zip(words, tags), key=lambda item: item[1]):
        part = [word for word, _ in members]
        if kind == 1:
            if len(part) != 1 or number(part[0]) is None:
                return None
            groups.append([number(part[0])])
        elif any(number(w) is not None for w in part):
            return None
        elif kind in (2, 3):
            if not all(w.isalpha() for w in part):
                return None
            if kind == 3:
                targets.append(" ".join(part))
            elif groups and len(groups[-1]) == 1:
                groups[-1].append(" ".join(part))
            else:
                return None
    if len(targets) == 1 and len(groups) >= 2 and all(len(g) == 2 for g in groups):
        return targets[0], tuple(map(tuple, groups))
    return None


class Reader(nn.Module):
    def __init__(self, vocab, blind, seed):
        super().__init__()
        self.vocab, self.blind, self.seed = vocab, blind, seed
        self.embedding = nn.Embedding(len(vocab)+3, 12, padding_idx=0)
        self.input = nn.Conv1d(12, 24, 5, padding=2)
        self.layers = nn.ModuleList(nn.Conv1d(24, 24, 5, dilation=d, padding=2*d) for d in (1, 2))
        self.good = nn.Linear(24, 2)
        self.tags = nn.Conv1d(24, 4, 1)

    def forward(self, x):
        mask = (x == 0).unsqueeze(1)
        h = self.input(self.embedding(x).transpose(1, 2)).relu().masked_fill(mask, 0)
        for layer in self.layers:
            h = (h+layer(h)).relu().masked_fill(mask, 0)
        return self.good(h.amax(-1)), self.tags(h)

    @torch.inference_mode()
    def predict(self, raw):
        if len(raw) > 600 or not raw.isascii():
            return None
        words = tokens(raw)
        if not 1 <= len(words) <= WIDTH or sum(number(w) is not None for w in words) < 2:
            return None
        good, tags = self(inputs([words], self.vocab, self.blind))
        if not good.argmax(1).item():
            return None
        return decode(words, tags[0, :, :len(words)].argmax(0).tolist())


def train(rows, seed, blind):
    texts, decisions, labels = zip(*rows, strict=True)
    counts = Counter(w for t in texts for w in t if number(w) is None)
    vocab = {w: i for i, w in enumerate(sorted(w for w in counts if counts[w] > 1), 3)}
    x = inputs(texts, vocab, blind)
    y = torch.tensor(decisions)
    z = torch.tensor([row + [-100]*(WIDTH-len(row)) for row in labels])
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, blind, seed)
        opt = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(8):
            for index in torch.randperm(len(rows)).split(64):
                good, tags = model(x[index])
                loss = nn.functional.cross_entropy(good, y[index])+nn.functional.cross_entropy(tags, z[index])
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
    return model.eval()


def variants():
    for seed in SEEDS:
        for blind in (False, True):
            yield f"{'shape' if blind else 'words'}-{seed}", seed, blind


def load(path, seed, blind):
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    vocab = bundle["vocab"]
    if (bundle["format"] != FORMAT or type(bundle["seed"]) is not int or bundle["seed"] != seed
            or bundle["blind"] is not blind or not isinstance(vocab, dict) or len(vocab) > 512
            or any(type(k) is not str or type(v) is not int for k, v in vocab.items())
            or sorted(vocab.values()) != list(range(3, len(vocab)+3))):
        raise ValueError("Bad inventory reader")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, blind, seed)
        model.load_state_dict(bundle["weights"], strict=True)
    if not all(torch.isfinite(t).all() for t in model.parameters()):
        raise ValueError("Invalid weights")
    return model.eval()


if __name__ == "__main__":
    import argparse
    from time import perf_counter
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    folder = parser.parse_args().directory
    torch.set_num_threads(1)
    rows = list(generated())
    folder.mkdir(exist_ok=False, parents=True)
    for key, seed, blind in variants():
        start = perf_counter()
        model = train(rows, seed, blind)
        with (folder/f"{key}.pt").open("xb") as f:
            torch.save(dict(format=FORMAT, vocab=model.vocab, blind=blind,
                            seed=seed, weights=model.state_dict()), f)
        print(key, sum(p.numel() for p in model.parameters()), round(perf_counter()-start, 3), flush=True)
