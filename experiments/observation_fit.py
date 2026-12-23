"""Generated minimal pairs for source eligibility and a two-mention program.

This module reads the pinned EWT lexicon only. Held conversations, keys,
archived predictions and other trained panels are not inputs.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch
from torch import nn

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import mention_ewt
import observation_native as links
from event_roles import tokens
from operation_program import Op, Program
from owner_choice import plain
from participant_lexicon import _regular


SEEDS = (17, 29, 43)
ARMS = ("linked", "unlinked")
PROGRAMS = tuple(Program(op, i, j) for op in Op for i, j in ((0, 1), (1, 0))
                 if i == 0 or op in (Op.SUBTRACT, Op.DIVIDE))
FORMAT = "observation-1"
WIDTH = 96


def lessons(size=4096, *, legacy=False):
    """Change one role, status or speech act. No values are exposed as features."""
    rng = Random(1039)
    pick = rng.choice

    def word():
        return "".join(pick("bcdfgjklmnpqrstvwxyz")+pick("aeiou") for _ in range(2))+pick("fklmnpt")

    for i in range(size):
        a, b, v, w, x, z = rng.sample(sorted({word() for _ in range(10)}), 6)
        actor, other = a.title(), b.title()
        item, different = x+"s", z+"s"
        past = _regular(v)[1]
        group = pick(("cartons", "houses", "stations", "bins", "racks", "tables"))
        first, last = rng.sample(range(3, 18), 2)
        total = first * last
        tail = pick((" in total", " altogether", "", " that week", " overall", " in all"))
        label = i % len(PROGRAMS)
        rows = [
            (pick((f"{actor} {past} {first} {item}, then {last} more",
                   f"{actor} {past} {first} {item} on Friday and another {last} today",
                   f"First {actor} {past} {first} {item} and later {last} {item}",
                   f"{first} red {item} and {last} blue ones were {past} by {actor}")), tail),
            (pick((f"Of {total} {item}, {actor} {past} all except {first}",
                   f"{actor} {past} all of the {total} {item} but {first}",
                   f"{actor} had {total} {item} and {past} all but {first}",
                   f"{actor} {past} {total} {item} on Saturday and {first} on Sunday")),
             " more on Saturday than on Sunday"),
            (pick((f"{actor} {past} all but {first} of {total} {item}",
                   f"All except {first} of the {total} {item} were {past} by {actor}",
                   f"Leaving {first} out, {actor} {past} the rest of the {total} {item}")), ""),
            (pick((f"{actor} {past} {first} {item} for every one of {last} {group}",
                   f"For each of {last} {group}, {actor} {past} {first} {item}",
                   f"{actor} {past} {first} {item} in each of {last} {group}",
                   f"{actor} {past} {last} {group} of {first} {item} apiece",
                   f"{actor} {past} {last} {group}, each with {first} {item}")), tail),
            (pick((f"{actor} {past} {total} {item} equally among {last} {group}",
                   f"{total} {item} were {past} by {actor} in {last} equal groups",
                   f"{actor} {past} {total} {item} in {last} {group}, equal amounts in each")),
             pick((" per group", " for each", " in one group", " apiece"))),
            (pick((f"Across {last} {group}, {actor} {past} {total} {item} evenly",
                   f"In {last} identical lots {actor} {past} {total} {item}")),
             pick((" per group", " in each", " in one lot"))),
        ]
        body, ending = rows[label]
        if label == 1 and "Saturday" not in body:
            ending = ""
        prefix = pick(("", "", f"As {other} watched, ", f"{other} was present. ",
                       "A correction. ", "Actually, ", "In the garden, ", f"With {other} there, ",
                       f"{other} observed while ", "I made a mistake earlier. ", "At school, "))
        suffix = pick((".", ".", f". {other} stood nearby.", f" while {other} rested.", ". It was fun."))
        source = prefix+body+suffix
        query = pick((f"How many {item} did {actor} {v}{ending}?",
                      f"How many {item} were {past} by {actor}{ending}?",
                      f"Can you say how many {item} {actor} {past}{ending}?",
                      f"What number of {item} did {actor} {v}{ending}?",
                      f"And {actor}, how many {item} did they {v}{ending}?"))
        if rng.random() < .12:
            # Division uses total and last. The original generator
            # inadvertently echoed the result (first) in that case.
            echo = first if legacy else next(w for w in tokens(body) if w.isdigit())
            query = f"Thinking about the {echo} and the other amount, "+query
        if rng.random() < .17:
            query = query[:-1]
        neg = rng.randrange(10)
        scene, question = source, query
        if neg < 3:
            question = query.replace(actor, other)
        elif neg < 5:
            question = " ".join(w if t == v else _regular(w)[1] if t == past else t
                                for t in tokens(query))
            query = " ".join(tokens(query))
        elif neg < 7:
            question = query.replace(item, different)
        elif neg == 7:
            question = pick((f"{actor} {past} more {item}.", f"I think {actor} {past} the {item}.",
                             "What should we talk about?", f"I like those {item}."))
        elif neg == 8:
            scene = pick(("Is it true that ", "Did you hear that ", "Could it be that "))+body+"?"
        else:
            scene = pick(("It is false that ", "I don't know whether ", "Imagine that ",
                          "Did you think that "))+body+"."
        yield source, query, 1, label
        yield scene, question, 0, -100


def features(words, start, vocab, forms, align):
    terms = tuple(w.lower() for w in words)
    hits = align(terms, start, forms) if align else [0]*len(terms)
    ids = [vocab.get(t, 1) for t in terms]
    bits = [[float(w.istitle()), float(w.isdigit()), float(j >= start), float(j == start),
             float(j == 0), float(hits[j])] for j, w in enumerate(words)]
    return ids, bits


def batch(examples):
    length = max(len(ids) for ids, _ in examples)
    ids = [i+[0]*(length-len(i)) for i, _ in examples]
    flags = [b+[[0.]*6]*(length-len(b)) for _, b in examples]
    return torch.tensor(ids, dtype=torch.long), torch.tensor(flags, dtype=torch.float32)


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.lexical = nn.Embedding(len(vocab)+2, 12, padding_idx=0)
        self.local = nn.Conv1d(18, 32, 5, padding=2)
        self.context = nn.Conv1d(32, 32, 5, padding=2)
        self.head = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 2+len(PROGRAMS)))

    def forward(self, ids, flags):
        valid = (ids != 0).unsqueeze(1)
        x = torch.cat([self.lexical(ids), flags], dim=-1).transpose(1, 2)
        x = self.local(x).relu()*valid
        x = self.context(x).relu()*valid
        right = flags[:, :, 2].unsqueeze(1)
        return self.head(torch.cat([(x*(1-right)).amax(2), (x*right).amax(2)], dim=1))


def train(folder, *, legacy=False):
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    forms = mention_ewt.verb_forms()
    rows = list(lessons(legacy=legacy))
    examples = [(tokens(s), tokens(q)) for s, q, _, _ in rows]
    if not legacy and any(w not in a for a, b in examples for w in b if w.isdigit()):
        raise ValueError("Echo outside the source")
    if any(not a or not b or len(a+b) > WIDTH for a, b in examples):
        raise ValueError("Invalid training pair")
    counts = Counter(t.lower() for a, b in examples for t in a+b if not t.isdigit())
    vocab = {w: i+2 for i, w in enumerate(sorted(w for w in counts if counts[w] >= 40))}
    data = batch([features(a+b, len(a), vocab, forms, links.python) for a, b in examples])
    truth = torch.tensor([r[2:] for r in rows], dtype=torch.long)
    receipt = dict(examples=sha256(json.dumps(rows).encode()).hexdigest(), rows=len(rows),
                   torch=str(torch.__version__), ewt=mention_ewt.PINS["train"],
                   vocab=len(vocab), setup_ms=round((perf_counter()-start)*1000, 3),
                   epochs=9, weights={})
    loss = nn.CrossEntropyLoss()
    for arm in ARMS:
        ids, flags = data
        if arm == "unlinked":
            flags = flags.clone()
            flags[:, :, -1] = 0
        for seed in SEEDS:
            start = perf_counter()
            torch.manual_seed(seed)
            model = Reader(vocab)
            optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
            for _ in range(receipt["epochs"]):
                for ix in torch.randperm(len(rows)).split(128):
                    optimizer.zero_grad(set_to_none=True)
                    out = model(ids[ix], flags[ix])
                    err = loss(out[:, :2], truth[ix, 0])+loss(out[:, 2:], truth[ix, 1])
                    err.backward()
                    optimizer.step()
            name = f"{arm}-{seed}"
            file = folder/(name+".pt")
            with file.open("xb") as f:
                torch.save(dict(format=FORMAT, vocab=vocab, arm=arm, seed=seed, state=model.state_dict()), f)
            raw = file.read_bytes()
            seconds = round(perf_counter()-start, 4)
            receipt["weights"][name] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                                            parameters=sum(p.numel() for p in model.parameters()),
                                            seconds=seconds)
            print(name, seconds, file=sys.stderr, flush=True)
    return receipt


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        import argparse
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("folder", type=Path)
        parser.add_argument("--legacy", action="store_true")
        args = parser.parse_args()
        print(json.dumps(train(args.folder, legacy=args.legacy), sort_keys=True, indent=2))
