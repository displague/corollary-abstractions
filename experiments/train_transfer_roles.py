"""Seeded training world. No benchmark text, evaluation modules or runtime grammars."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from string import ascii_lowercase
from time import perf_counter

import torch
import transfer_roles as roles

DIRECTORY = Path(__file__).resolve().parent / "results/transfer-roles"
SEEDS = (11, 23, 47)
UNITS = "marbles books shares roses cards coins yards tickets badges buttons stones beads cones files".split()

# Labels are generated from the event before rendering. No templates run at inference.
EVENTS = (
    "{a} gave {b} {n} {u}", "{a} sent {b} {n} {u}", "{a} passed {b} {n} {u}",
    "{a} handed {b} {n} {u}", "{a} paid {b} {n} {u}", "{a} lent {b} {n} {u}",
    "{a} returned {n} {u} to {b}", "{a} shipped {n} {u} to {b}",
    "{a} brought {n} {u} to {b}", "{a} transferred {n} {u} to {b}",
    "{a} donated {n} {u} to {b}", "{a} sent {n} {u} over to {b}",
    "{a} gave {n} of the {u} to {b}", "{a} delivered {n} {u} to {b}",
    "{b} received {n} {u} from {a}", "{b} took {n} {u} from {a}",
    "{b} collected {n} {u} from {a}", "{b} got {n} {u} from {a}",
    "{b} accepted {n} {u} from {a}", "{b} picked up {n} {u} from {a}",
    "{b} was sent {n} {u} by {a}", "{b} was paid {n} {u} by {a}",
    "{b} was given {n} {u} by {a}", "{b} was handed {n} {u} by {a}",
    "{n} {u} were delivered by {a} to {b}", "{n} {u} went from {a} to {b}",
    "{n} {u} were given to {b} by {a}", "{n} {u} were sent to {b} by {a}",
    "from {a}, {b} received {n} {u}", "to {b}, {a} sent {n} {u}",
    "{a} has now sent {b} {n} {u}", "{b} just got {n} {u} from {a}",
)
QUESTIONS = (
    "What is the net change for {a}", "How many {u} did {a} gain or lose",
    "What about {a}", "And {a}", "What happened to {a}'s balance",
    "What's {a}'s net gain", "What's the change in {a}'s stock",
    "How much did {a} end up ahead or behind", "Did {a} come out ahead, and by how much",
    "Give the signed change in {u} for {a}", "How did {a} do overall",
    "How many more or fewer {u} does {a} have now", "What about the other side, {a}",
    "For {a}, what's the difference in {u}", "How did that affect {a}",
    "How has the number of {u} held by {a} changed",
)
NEGATIVE = (
    "Maybe {event}", "Imagine {event}", "I heard {event}", "Someone said {event}",
    "Suppose {event}", "What if {event}", "It isn't true that {event}",
    "I don't think {event}", "Can you confirm whether {event}", "They say {event}",
    "{a} didn't give {b} {n} {u}", "{b} never received {n} {u} from {a}",
    "{a} might send {n} {u} to {b}", "{b} will get {n} {u} from {a}",
    "{a} plans to give {b} {n} {u}", "{a} wants to send {n} {u} to {b}",
    "{a} has {n} {u}", "{a} and {b} are counting {n} {u}", "I saw {a} today",
    "{a} gave {b} some {u}", "Where is {a}", "My name is {a}",
    "I ran {n} miles", "How are you", "That's helpful", "Did {a} win",
    "What color are the {u}", "Does {b} like {u}", "I like {u}", "Let's talk about {a}",
)
PREFIXES = ("", "", "", "Later, ", "Afterwards ", "At the market ", "Yesterday ",
            "Then ", "In return, ", "On Tuesday ", "This time ", "At noon, ")


def training():
    rng = Random(8701)

    def name():
        return "Z" + "".join(rng.choices(ascii_lowercase, k=7))

    examples = []
    for kind, total in ((1, 1400), (2, 650), (0, 950)):
        for _ in range(total):
            a, b, n, u = name(), name(), str(rng.randint(1, 999)), rng.choice(UNITS)
            fields = dict(a=a, b=b, n=n, u=u)
            event = rng.choice(EVENTS).format(**fields)
            if kind == 1:
                suffix = rng.choice((".", ".", " at the fair.", " yesterday.", " in exchange."))
                raw = rng.choice(PREFIXES)+event+suffix
            elif kind == 2:
                raw = rng.choice(("", "", "Overall, ", "So, "))+rng.choice(QUESTIONS).format(**fields)+"?"
            else:
                raw = rng.choice(NEGATIVE).format(event=event, **fields)+"."
            raw = raw[0].upper()+raw[1:]
            words = roles.tokens(raw)
            label = roles.NONE
            if kind == 1:
                label = (1, words.index(a), words.index(b), words.index(n), words.index(u), -1)
            if kind == 2:
                label = (2, -1, -1, -1, -1, words.index(a))
            examples.append((raw, label))
    rng.shuffle(examples)
    return examples


def variants():
    for seed in SEEDS:
        for blind in (False, True):
            yield f"{'shape' if blind else 'words'}-{seed}", seed, blind


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    directory = parser.parse_args().directory
    directory.mkdir(exist_ok=False, parents=True)
    torch.set_num_threads(1)
    rows = training()
    print("labels", Counter(p[0] for _, p in rows), flush=True)
    print("train", sha256(json.dumps(rows).encode()).hexdigest(), flush=True)
    for key, seed, blind in variants():
        start = perf_counter()
        model = roles.train(rows, seed, blind=blind)
        dest = directory/f"{key}.pt"
        roles.save(model, dest)
        print(key, sum(p.numel() for p in model.parameters()), sha256(dest.read_bytes()).hexdigest(),
              round(perf_counter()-start, 3), "seconds", flush=True)


if __name__ == "__main__":
    main()
