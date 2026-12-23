"""Opened diagnostic. Answer keys supply positions here, never for scoring real readers."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import typed_grade as grade
from typed_grade import capture, loss, old, trial, typed
import typed_replay


def positions(pairs, expected):
    addresses = {}
    for i, ((scene, question), answer) in enumerate(zip(pairs, expected, strict=True)):
        if not answer["owner"]:
            continue
        source = answer if i >= 8 or answer["value"] is not None else expected[i ^ 1]
        left, right = source["owner"].lower(), answer["owner"].lower()
        words = typed.reader.tokens(scene+" "+question)
        start = len(typed.reader.tokens(scene))
        addresses[words] = [words[:start].index(left), words.index(right, start)]
    return addresses


def inspect(strategy, pairs, addresses):
    raw = []
    vocab = typed.models()[0].vocab
    for i, pair in enumerate(pairs, 1):
        words = typed.reader.tokens(" ".join(pair))
        if words not in addresses:
            continue
        wanted = addresses[words]
        votes = strategy.decisions(words)
        tags = typed.majority([(True, t) for _, t in votes])
        found = None if tags is None else [[j for j, t in enumerate(tags) if t == k] for k in (1, 2)]
        raw.append(dict(session=i, positions=wanted, found=found, oov=[words[j] not in vocab for j in wanted],
                        eligible=sum(ok for ok, _ in votes) >= 2, exact=found == [[w] for w in wanted]))
    return raw


def replace_people(normal, addresses, mode, vetoed=None):
    def check(words, decisions, start, *, check=True):
        if mode == "observed":
            result = normal(words, decisions, start, check=check)
            if vetoed is not None and result is None and words in addresses:
                before = normal(words, decisions, start, check=False)
                if before and before["people"] == addresses[words]:
                    vetoed.add(words)
            return result
        if mode == "require":
            result = normal(words, decisions, start, check=check)
            return result if result and None not in result["people"] else None
        if mode != "oracle":
            raise ValueError("Unknown intervention")
        if words not in addresses:
            return normal(words, decisions, start, check=check)
        # Preserve disagreement, gate and category. Do not erase a
        # category collision or repair an abstention caused by a tie.
        a, b = addresses[words]

        def provide(tokens):
            votes = decisions(tokens)
            tags = typed.majority(votes)
            if tags is None or 3 in (tags[a], tags[b]):
                return votes
            fixed = [0 if t in (1, 2) else t for t in tags]
            fixed[a], fixed[b] = 1, 2
            return [(True, fixed)]*3
        return normal(words, provide, start, check=check)
    return check


def study():
    pairs = trial.pairs()
    expected = grade.labels(pairs, old.pinned("typed_keys.json", grade.KEY))
    addresses = positions(pairs, expected)
    strategy, _ = typed_replay.build("words")
    observed = json.loads((trial.ROOT/"results/typed_grade.json").read_bytes())["split"]["words"]
    raw = inspect(strategy, pairs, addresses)
    runs, vetoed = {}, set()
    for method in ("observed", "require", "oracle"):
        chat = typed.factory(strategy)
        with patch.object(typed, "roles", replace_people(typed.roles, addresses, method, vetoed)):
            sessions = [capture.session(chat, lines) for lines in pairs]
        values = [loss.public_chat.extract(r["replies"][-1]) for r in sessions]
        marks = grade.marks(values, expected)
        first = [i for i, r in enumerate(sessions, 1) if loss.public_chat.extract(r["replies"][0]) is not None]
        if method == "observed" and (marks["codes"] != observed["strict"]["codes"] or first != observed["strict_first"]):
            raise ValueError("Different decisions")
        runs[method] = dict(**marks, first=first)
    matched = [i for i, pair in enumerate(pairs, 1) if typed.reader.tokens(" ".join(pair)) in vetoed]
    exact = {row["session"] for row in raw if row["exact"]}
    supported = []
    for j in observed["strict"]["confirmed_pairs"]:
        if j <= 4:
            both = {2*j-1, 2*j}
            if both <= exact and both.intersection(observed["owners"]) and both.intersection(matched):
                supported.append(j)
    return dict(addresses=raw, runs=runs, inputs=trial.INPUT, weights=typed.PIN, key=grade.KEY,
                exact_mismatch_vetoes=matched, supported_owner_pairs=supported)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with trial.plain.offline(), torch.inference_mode():
        print(json.dumps(study(), sort_keys=True, indent=2))
