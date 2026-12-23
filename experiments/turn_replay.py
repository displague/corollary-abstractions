"""Replay the older histories, unmodified public inputs and exact script replies."""
from fractions import Fraction
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_replay as old
import turn_bounds
import turn_reader as reader
from turn_capture import trial, plain


PUBLIC = ("full", "typed", "guarded")


def script_factory(candidate=None):
    return reader.factory(candidate)


def scripts(method, reference, *, factory=script_factory):
    suite = old.loss.whole_chat
    scores, replies = old.ROLE._scripts(factory, method, suite)
    changed = [dict(script=case.name, turn=i, frozen=a, current=b)
               for case, left, right in zip(suite.CASES, reference, replies, strict=True)
               for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b]
    return dict(scores=scores, changed=changed)


def measure(method, cases, labels, *, factory=None):
    instance = (factory or reader.factory)(method)
    rows = [trial.session(instance, lines) for lines in cases]
    earlier = [[i, j] for i, row in enumerate(rows, 1) for j, text in enumerate(row["replies"][:-1], 1)
               if isinstance(old.loss.public_chat.extract(text), Fraction)]
    values = old.grade.numbers(rows, old.loss.public_chat.extract, -1)[0]
    return dict(**old.grade.marks(values, labels),
                exact=turn_bounds.bounds.evidence(rows, cases, labels)["exact"], prior_numbers=earlier,
                digest=old.ROLE._digest([dict(row, ns=None) for row in rows]))


def run():
    methods, _ = reader.compose()
    root = reader.ROOT
    baseline = json.loads((root/"turn_bounds.json").read_bytes())
    first = json.loads((root/"typed_replay.json").read_bytes())["runs"]["words"]
    groups = turn_bounds.groups()
    scripts_held, reference = old.ROLE._scripts(script_factory, methods["frozen"], old.loss.whole_chat)
    if scripts_held != first["report"]["scripts"]["candidate"]:
        raise ValueError("Different frozen replies")
    histories, checks, broader = {}, {}, {}
    previous = old.chat.factory
    for name, method in methods.items():
        histories[name] = {k: measure(method, lines, keys) for k, lines, keys in groups}
        checks[name] = scripts(method, reference)
        if name in ("inferred", "turn", "source", "add"):
            for label, row in histories[name].items():
                if (row["codes"] != baseline[label][name]["codes"]
                        or row["exact"] != baseline[label][name]["proof"]["exact"]):
                    raise ValueError("Bound changed")
        if name in PUBLIC:
            # Replay the legacy suite using its own default Chat for all controls.
            def factory(candidate=None):
                return reader.factory(candidate) if candidate is method else previous(candidate)
            with patch.object(old.chat, "factory", factory):
                broader[name] = old.replay(method)
            report = broader[name]["public"]["report"]
            if report["scripts"]["candidate"] != checks[name]["scores"]:
                raise ValueError("Different script replies")
    if histories["full"] != histories["typed"] or checks["full"] != checks["typed"]:
        raise ValueError("Different implementation outcomes")
    for writer in ("earlier", "recent", "typed"):
        for mode, row in broader["full"][writer].items():
            if row["digest"] != broader["typed"][writer][mode]["digest"]:
                raise ValueError("Different inventory outcomes")
    return dict(weights=reader.PIN, opened=histories, scripts=checks, broader=broader)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
