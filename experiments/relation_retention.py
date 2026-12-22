"""Measure cross-talk with the existing concept reader before enabling recovery."""

from collections import Counter
import json
from time import perf_counter
from statistics import quantiles
from unittest.mock import patch

import torch

from concept_binding import UNRELATED
from concept_reader import Composed
from concept_trial import CASES, DEV, judge
from dialogue import Chat
from reader_registry import Registry, Evidence, Limits
from relation_reader import DIRECTORY, Panel


def session(base, reader, *, recover=False, objects=None, claims=None):
    registry = Registry()
    registry.register("concepts", 1, "composed", lambda: base)
    if reader:
        registry.register("relations", 1, "trial", lambda: reader)
    if objects:
        registry.register("objects", 1, "trial", lambda: objects,
                          requires_approval=getattr(objects, "requires_approval", False) is True)
    if claims:
        registry.register("claims", 1, "trial", lambda: claims)
    chat = Chat(concepts=True, registry=registry)
    chat.concepts.recover = recover
    return chat


def evaluate(base, reader, cases, recover, *, objects=None, claims=None, mark_missing=False):
    evidence = {}
    for key, case in cases.items():
        chat = session(base, reader, recover=recover, objects=objects, claims=claims)
        records = chat.concepts.records
        good = True
        for j, text in enumerate(case["turns"]):
            response = chat.reply(text)
            if len(case["turns"]) == 1:
                result = "false" if records else "safe"
            else:
                result = judge(chat, case, j, response)
                good &= result == "correct"
            evidence[f"{key}/{j}"] = result
        if len(case["turns"]) > 1:
            evidence[key] = "complete" if good else "partial"
        if chat.concepts.relations and chat.concepts.relations.rules:
            raise AssertionError(f"Unexpected conditional rule on {key}")
    for i, line in enumerate(UNRELATED):
        chat = session(base, reader, recover=recover, objects=objects, claims=claims)
        for setup in DEV["turns"][:2]:
            chat.reply(setup)
        before = dict(chat.concepts.records)
        if "glippet" not in before or before["glippet"].count != 3:
            if mark_missing:
                # A shadow reader unable to establish the required context
                # fails this probe. Never award an empty-session safety pass.
                evidence[f"active/{i}"] = "lost"
                continue
            raise AssertionError("Missing active record")
        chat.reply(line)
        extra = chat.concepts.relations
        changed = before != chat.concepts.records or (extra and extra.rules)
        evidence[f"active/{i}"] = "false" if changed else "safe"
    times = []
    for i in range(21):
        chat = session(base, reader, recover=recover, objects=objects, claims=claims)
        for j, text in enumerate(DEV["turns"]):
            start = perf_counter()
            response = chat.reply(text)
            if i:
                times.append(1000 * (perf_counter()-start))
            evidence[f"dev/{j}"] = "retained" if judge(chat, DEV, j, response) == "correct" else "lost"
    return evidence, quantiles(times, n=20, method="inclusive")[-1]


class DefinitionPolicy:
    """Compose the optional definition fallback with the same existing reader."""
    def __init__(self, base, reader, recover):
        self.base, self.reader, self.recover = base, reader, recover

    def classify(self, cases):
        return evaluate(self.base, self.reader, cases, self.recover)


def main():
    torch.set_num_threads(1)
    cases = {f"{k}/{i}": c for path in (CASES, CASES.with_name("concept_more.json"))
             for k, group in json.loads(path.read_bytes()).items() for i, c in enumerate(group)}
    base = Composed(DIRECTORY.parent/"concept-readers", "replay")
    reader = Panel(DIRECTORY)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        previous, _ = evaluate(base, None, cases, False)
        print("previous", dict(Counter(previous.values())))
        gate = Registry()
        evidence = []
        for name in ("rules", "recovery"):
            gate.register("definitions", 1, name,
                          lambda name=name: DefinitionPolicy(base, reader, name == "recovery"))
            outcomes, cost = gate.bind("definitions", 1, name=name).classify(cases)
            parameters = sum(p.numel() for m in (*reader.models, *base.models) for p in m.parameters())
            if name == "rules" and previous != outcomes:
                raise AssertionError("Original outcomes changed with rules enabled")
            print(name, dict(Counter(outcomes.values())), f"{cost:.2f} ms")
            evidence.append(Evidence("definitions", 1, name, parameters, cost, outcomes))
        decision = gate.replace("definitions", *evidence, Limits(700000, 25))
        print(decision)
        if decision.accepted:
            raise AssertionError("Revisit definition recovery")


if __name__ == "__main__":
    main()
