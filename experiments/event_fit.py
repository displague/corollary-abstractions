"""Train single-turn pointers. Synthetic grammar is training material only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import sys
from pathlib import Path
from random import Random
from string import ascii_lowercase
from time import perf_counter

import torch

from event_roles import tokens
import inventory_reader as reader
import mention_ewt
from owner_choice import plain


ARMS = ("syntax", "joint", "lower")
# @ marks the actor, % a bystander, ! the predicate. No template is used at inference.
ACTIVE = (
    "@ ! #.", "At work, @ ! #.", "With % watching, @ ! #.",
    "As % waited, @ ! #.", "Yesterday @ ! # for %.", "@ ! # near %.",
    "In front of %, @ ! #.", "After lunch, @ ! # while % watched.",
    "% was nearby when @ ! #.", "According to %, @ ! #.",
    "@ ! # according to %.", "The receipt says @ ! #.",
    "On the way home @ ! #.", "@, accompanied by %, ! #.",
    "Once % left, @ ! #.", "At noon @ ! # and % looked on.",
    "Before breakfast, @ ! #.", "At the market @ ! #.",
    "@ ! # with help from %.", "On Friday, @ ! # in the shop.",
    "I heard that @ ! #.", "% reported that @ ! #.",
)
BASE = (
    "Today % saw @ ! #.", "We heard @ ! #.", "My notes say @ did ! #.",
    "% watched @ ! #.", "At the park % helped @ ! #.",
    "I saw @ ! # while % was there.", "% came to see @ ! #.",
    "I saw @ ! #.", "At the store, % noticed @ ! #.",
    "With % present, @ did ! #.", "@ did ! # as % waited.",
    "@ did ! # in front of %.", "I saw @ ! # beside %.",
)
PASSIVE = (
    "# were ! by @.", "At the time, # were ! by @.",
    "In front of %, # were ! by @.", "# were ! by @ as % waited.",
    "According to %, # were ! by @.", "The # were ! by @ near %.",
    "% watched as the # were ! by @.",
)
NOMINAL = (
    "The parcel for @ held #.", "In @'s bag there were #.", "@ has #.",
    "@'s box contained #.", "@ owns #.", "There were # in @'s basket.",
    "% looked at @'s bag of #.", "A shipment for @ included #.",
    "There are #.", "We have #.", "I found #.", "By noon there were #.",
    "The school has #.", "On Wednesday we counted #.",
)
QUESTIONS = (
    "How many $ did @ !?", "How many $ did @ ! in total?",
    "In all how many $ did @ !?", "What number of $ did @ !?",
    "How many $ did @ ! altogether?", "What was the number of $ @ did !?",
    "How many more $ than & did @ !?", "How many of the $ did @ !?",
    "Of those, how many $ did @ !?", "Did @ ! many $? How many?",
    "How many $ did @ ! near %?", "How many $ did @ ! while % watched?",
    "Can you say how many $ @ did !?", "What did @ ! in $ overall?",
    "How many $ did @ ! at the store?", "How many $ did @ ! for %?",
)
PASSIVE_QUESTIONS = (
    "How many $ were ! by @?", "In total how many $ were ! by @?",
    "How many $ has @ !?", "How many $ had @ ! that day?",
    "How many $ were ! by @ while % watched?",
)
NOMINAL_QUESTIONS = (
    "What is @'s total for $?", "How many $ belong to @?",
    "How many $ were in @'s bag?", "How many $ are there for @?",
    "How many $ does @ have?", "How many $ has @ got?",
    "What about @'s $?", "What is the count of $ for @?",
    "How many $ are there?", "How many $ do we have?",
    "How many more $ than & are there?", "What is the total?",
    "How many $ did we !?", "How many $ are left?",
)


def generated():
    rng = Random(9765)

    def nonce():
        return "".join(rng.choices(ascii_lowercase, k=8))

    for _ in range(5400):
        person, observer = nonce().title(), nonce().title()
        a, b, verb = nonce(), nonce(), nonce()
        items = [str(rng.randint(2, 50)), a, "and", str(rng.randint(2, 50)), b]
        if rng.randrange(2):
            items.insert(1, nonce())
        if rng.randrange(3) == 0:
            items.extend(("and", str(rng.randint(2, 50)), nonce()))
        for query in (False, True):
            bank = ((QUESTIONS, QUESTIONS, PASSIVE_QUESTIONS, NOMINAL_QUESTIONS) if query else
                    (ACTIVE, BASE, PASSIVE, NOMINAL))
            family = rng.choice(bank)
            pattern = rng.choice(family)
            predicate = verb+"ed" if family in (ACTIVE, PASSIVE, PASSIVE_QUESTIONS) else verb
            values = {"@": ([person], 1), "%": ([observer], 3), "!": ([predicate], 2),
                      "#": (items, 0), "$": ([a], 0), "&": ([b], 0)}
            raw, tags = [], []
            for word in tokens(pattern):
                part, role = values.get(word, ([word], 0))
                raw.extend(part)
                tags.extend([role]*len(part))
            if raw[0].isalpha():
                raw[0] = raw[0].capitalize()
            yield tuple(raw), tuple(tags), "query" if query else "source"


def prepare(words, mode, vocab, lowercase=False):
    if lowercase:
        words = tuple(w.lower() for w in words)
    return ("<"+mode+">", *(w if w in vocab or reader.number(w) is not None else
                             "<title>" if w.istitle() else "<other>" for w in words))


def examples(arm):
    if arm not in ARMS:
        raise ValueError("Unknown training arm")
    rows = list(generated())
    if arm != "syntax":
        rows.extend((words, tags, "pos") for words, tags in mention_ewt.examples("train") if len(words) < 96)
    counts = Counter(w.lower() if arm == "lower" else w for words, _, _ in rows for w in words)
    vocab = {w for w in sorted(counts, key=lambda w: (-counts[w], w))[:500]
             if counts[w] >= 4 and reader.number(w) is None}
    return [(prepare(words, mode, vocab, arm == "lower"), int(1 in tags), [0, *tags])
            for words, tags, mode in rows]


def train(arm, directory):
    rows = examples(arm)
    directory.mkdir(parents=True, exist_ok=False)
    weights = {}
    for seed in reader.SEEDS:
        start = perf_counter()
        model = reader.train(rows, seed, False)
        if len(model.vocab) > 512:
            raise ValueError("Unsupported vocabulary")
        path = directory/f"mention-{seed}.pt"
        with path.open("xb") as f:
            torch.save(dict(format=reader.FORMAT, vocab=model.vocab, blind=False, seed=seed,
                            weights=model.state_dict()), f)
        data = path.read_bytes()
        weights[path.stem] = dict(sha256=sha256(data).hexdigest(), bytes=len(data), vocab=len(model.vocab),
                                  parameters=sum(p.numel() for p in model.parameters()),
                                  seconds=round(perf_counter()-start, 4))
        print(arm, seed, weights[path.stem]["seconds"], file=sys.stderr, flush=True)
    return dict(rows=len(rows), arm=arm, examples=sha256(json.dumps(rows).encode()).hexdigest(),
                tags=dict(Counter(y for _, _, tags in rows for y in tags)), weights=weights,
                torch=str(torch.__version__), epochs=8, ewt=mention_ewt.PINS["train"] if arm != "syntax" else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(train(args.arm, args.directory), sort_keys=True, indent=2))
