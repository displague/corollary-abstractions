"""Teach a request decision and three token roles. Training only, see TYPED-REQUEST.md."""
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

import fit_role_sources
import inventory_context
import inventory_reader as reader
import role_data
import role_mawps
from owner_choice import plain


DIRECTORY = reader.DIRECTORY.parent/"typed-request"

# One tag per role, irrespective of whether the predicted people coincide.
# A distinct observer can occur on either side of the actor.
SOURCES = (
    "@ packed #.", "@ picked up # at the market.", "Outside, @ found #.",
    "In the shed @ keeps #.", "Today @ has #.", "At home @ had #.",
    "@ brought # to school.", "With % watching, @ counted #.",
    "% saw @ collect #.", "@ arrived with #.", "@ bought #.",
    "@ took # to the office.", "@ found # under the bench.",
    "@'s bag contains #.", "The box belonging to @ held #.",
    "When % left, @ still owned #.", "% watched @ pack #.",
    "@ carried # while % waited.", "@ has # and % has another bag.",
    "@ got #. % was there too.", "@ listed # in the notebook.",
    "In front of %, @ sorted #.", "@ saw #.", "@ collected # this morning.",
)
UNSUPPORTED = (
    "% only guessed @ had #.", "@ hoped to buy #.", "I doubt @ bought #.",
    "@ denied taking #.", "@ might have #.", "If @ had #, that would help.",
    "@ says the plan is to bring #.", "% wants @ to pack #.",
    "Perhaps @ spotted #.", "% suggested changing @'s count to #.",
    "Could @ bring #?", "@ didn't collect #.", "We never saw @ buy #.",
    "We don't know if @ got #.", "@ almost picked up #.",
    "@ will need # next week.", "@ was supposed to receive #.",
    "Someone claims @ owns #. We have no confirmation.",
    "@'s request for # was rejected.", "No one knows if @ has #.",
)
REQUESTS = (
    "How many $ did @ have?", "How many $ did @ pack?", "How many $ has @ got?",
    "What's @'s total for $?", "What number of $ did @ collect?",
    "How many $ were there for @?", "How many $ belong to @?",
    "How many $ were in @'s bag?", "How many $ does @ own?",
    "How many $ did @ find?", "Count @'s $.", "How many $ did @ buy?",
    "Give me the count of $ for @.", "What was the number of $ for @?",
    "For @ alone, how many $?", "How many of these were @'s $?",
    "Can you give @'s total number of $?", "What did @ have in $ altogether?",
    "How many $ did @ bring?", "What's the total count of $ for @?",
)
PRICES = (
    ("@ paid # dollars for $ and # dollars for delivery.", "How many $ did @ buy?"),
    ("At the store $ cost # dollars and % cost # dollars.", "How many $ did @ take?"),
    ("@ saw $ for # dollars each and % for # dollars each.", "How many $ did @ see?"),
    ("@ paid # for $ and # for %.", "How many $ did @ purchase?"),
    ("The fee for $ is # dollars or # dollars for children.", "How many $ were sold?"),
    ("@ has # boxes of $ plus # loose $.", "How many individual $ does @ have?"),
    ("@ put # bags of $ beside # extra $.", "How many $ are there?"),
    ("@ had # $ and # % before giving some away.", "How many $ remain?"),
)


def tagged(pattern, rng, name, other, item, target, *, query=False):
    words, tags = [], []
    for token in reader.tokens(pattern):
        if token == "@":
            part, role = (name,), 2 if query else 1
        elif token == "%":
            part, role = (other,), 0
        elif token == "#":
            part, role = item or (str(rng.randint(2, 18)),), 0
        elif token == "$":
            part, role = target, 3 if query else 0
        else:
            part, role = (token,), 0
        words.extend(part)
        tags.extend([role]*len(part))
    return tuple(words), tags


def generated():
    rng = Random(6107)
    def nonce():
        return "".join(rng.choices(ascii_lowercase, k=11))

    for i, (words, _, tags) in enumerate(reader.generated()):
        # Reuse the original random noun groups with no real world knowledge.
        start = tags.index(1)
        stop = len(tags)-tags[::-1].index(2)
        item = words[start:stop]
        target = tuple(w for w, role in zip(words, tags, strict=True) if role == 3)
        person, other = nonce(), nonce()
        if i % 6 == 0:
            scene, query = rng.choice(PRICES)
            item = None
            eligible = 0
        else:
            eligible = int(i % 6 not in (1, 2))
            scene = rng.choice(SOURCES if eligible else UNSUPPORTED)
            query = rng.choice(REQUESTS)
        left, a = tagged(scene, rng, person, other, item, target)
        # A standalone assertion or proposal does not ask for a total.
        yield left, 0, a
        # Eligibility here means that the source/question types support a
        # count. Literal identity is deliberately checked outside the network.
        for requested in (person, other):
            right, b = tagged(query, rng, requested, other, item, target, query=True)
            yield left+right, eligible, a+b


def lessons(*, audit_tokens=False):
    original, base = role_data.dataset()
    english, audit = role_mawps.dataset(strict=True)
    if base["train_sha256"] != fit_role_sources.BASE or audit["train_sha256"] != fit_role_sources.SOURCES["third"]:
        raise ValueError("Changed excluded or training population")
    groups = {"roles": list(generated()), "lists": [], "programs": [], "english": []}
    for i, (words, y, tags) in enumerate(inventory_context.examples("masked")):
        groups["lists"].append((words, y, [3 if t == 3 else 0 for t in tags]))
        # Strip the question by taking only the annotated list.
        if i % 4 == 0:
            start, stop = tags.index(1), len(tags)-tags[::-1].index(2)
            groups["lists"].append((words[start:stop], 0, [0]*(stop-start)))
    for name, rows in (("programs", original), ("english", english)):
        for raw, program in rows:
            words = reader.tokens(raw)
            groups[name].append((words, int(program is not None), [0]*len(words)))
    kept, omitted = [], Counter()
    for name, examples in groups.items():
        for words, y, tags in examples:
            if len(words) != len(tags):
                raise ValueError("Role misalignment")
            if 1 <= len(words) <= reader.WIDTH:
                kept.append((words, y, tags))
            else:
                omitted[name] += 1
    if audit_tokens:
        return kept
    # The ABI allows 512 non-special entries. Singletons are unknown in
    # the original trainer. Give out-of-vocabulary occurrences unique IDs
    # only in the training text so the existing trainer collapses them.
    counts = Counter(w for words, _, _ in kept for w in words if reader.number(w) is None)
    common = set(sorted(counts, key=lambda w: (-counts[w], w))[:512])
    rows = [(tuple(w if w in common or reader.number(w) is not None else f"<{i}-{j}>"
                   for j, w in enumerate(words)), y, tags) for i, (words, y, tags) in enumerate(kept)]
    return rows, dict(input_counts={k: len(g) for k, g in groups.items()}, omitted=dict(omitted),
                      synthetic=base["train_sha256"], screened=audit["train_sha256"],
                      training=inventory_context.digest(kept), prepared=inventory_context.digest(rows),
                      labels=dict(Counter(y for _, y, _ in kept)))


def run(directory):
    rows, audit = lessons()
    directory.mkdir(exist_ok=False, parents=True)
    weights = {}
    for seed in reader.SEEDS:
        start = perf_counter()
        model = reader.train(rows, seed, False)
        if len(model.vocab) > 512:
            raise ValueError("Unsupported vocabulary")
        path = directory/f"typed-{seed}.pt"
        with path.open("xb") as f:
            torch.save(dict(format=reader.FORMAT, vocab=model.vocab, blind=False, seed=seed,
                            weights=model.state_dict()), f)
        b = path.read_bytes()
        weights[path.stem] = dict(sha256=sha256(b).hexdigest(), bytes=len(b),
                                  parameters=sum(p.numel() for p in model.parameters()),
                                  seconds=round(perf_counter()-start, 4))
        print(seed, weights[path.stem]["seconds"], file=sys.stderr, flush=True)
    return dict(**audit, epochs=8, weights=weights, rows=len(rows), torch=str(torch.__version__))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(run(args.directory), sort_keys=True, indent=2))
