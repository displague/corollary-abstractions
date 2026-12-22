"""Replay earlier scripts through offline chat with optional question readers."""

import argparse
from collections import Counter
from contextlib import contextmanager
import json

import torch

from dialogue import Chat
from dissent_gate import old_edits, prior_lessons, regressions
from edit_trial import digest
from gap_controls import Probe
from gap_reader import DIRECTORY, SEEDS, register
from lesson_trial import (Claims, Complete, Composed, Guarded, REPORT, ROOT, Rules, models,
                          retained, state)
from reader_registry import Registry
from stance_history import offline, persist

HISTORY = ROOT/"gap_history.json"


@contextmanager
def readers():
    hashes, owner, teacher = models()
    if hashes != json.loads(REPORT.read_bytes())["hashes"]:
        raise ValueError("Lesson dependencies changed")
    registry = Registry()
    register(registry, ROOT)
    pointer = registry.bind("report_gap", 1).load()
    if not pointer or pointer.vocab != owner.models[0].vocab:
        raise ValueError("Missing reader or vocabulary mismatch")
    for seed in SEEDS:
        path = DIRECTORY/f"gap-{seed}.pt"
        hashes[path.relative_to(ROOT).as_posix()] = digest(path)
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims,
                 report_vocabulary=teacher, owners=owner)
    nets = [m for p in (base, rules, guard, claims, owner, teacher, pointer) for m in p.models]
    before = [state(m) for m in nets]
    yield hashes, prior, pointer
    if before != [state(m) for m in nets]:
        raise AssertionError("Inference modified a model")


def factory(prior, gap):
    registry = Registry()
    for name, model in prior.items():
        registry.register(name, 1, "fixed", lambda model=model: model)
    if gap is not None:
        registry.register("report_gap", 1, "test", lambda: gap)
    return lambda: Chat(lessons=True, registry=registry)


def observed(create, questions):
    def make():
        chat = create()
        reply = chat.reply

        def track(text):
            before = chat.concepts.instances.pending_word
            message = reply(text)
            after = chat.concepts.instances.pending_word
            if after is not None and after is not before:
                questions[after.text] += 1
            return message

        chat.reply = track
        return chat
    return make


def run():
    with readers() as (hashes, prior, pointer):
        owner = prior["owners"]
        data = {}
        for name, method in dict(full=None, pointer=pointer, checked=Probe(pointer.vocab, owner, pointer)).items():
            create = factory(prior, method)
            questions = {k: Counter() for k in ("rules", "edits", "lessons")}
            old = retained(observed(create, questions["rules"]))
            dev = dict(**old_edits(observed(create, questions["edits"]), owner, detailed=True),
                       **prior_lessons(observed(create, questions["lessons"]), owner,
                                       prior["report_vocabulary"], detailed=True))
            record = dict(retained=old, development=dev, first={}, missed={}, questions=questions)
            print(name, "new questions", {k: sum(v.values()) for k, v in questions.items()})
            data[name] = record
            record["failures"] = regressions(data["full"], record)
            print(name, "earlier regressions", len(record["failures"]), record["failures"][:5], flush=True)
            for group in ("af ag", "aj ak", "al am"):
                rows = [row for k, row in dev.items() if k[:2] in group.split()]
                counts = Counter(complete=sum(r["complete"] for r in rows),
                                 writes=sum(len(r["writes"]) for r in rows),
                                 unsupported=sum(r["unsupported"] for r in rows))
                print(group, counts, flush=True)
        return dict(hashes=hashes, results=data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), HISTORY, args.write)


if __name__ == "__main__":
    main()
