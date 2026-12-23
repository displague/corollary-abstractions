"""Opened interventions, then replication with a second independent writer."""
import argparse
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_replay as replay
import event_score as evaluate
from event_capture import chat, grade, old, plain
import event_capture as trial


INPUT = "06d6cd26e399e85c3d01057fd1815e2f1957a1193328b7ac732a102eedfe5343"
KEY = "6d3cea131738191fad062f4914c7208080044e962dba4cda702398705bf4904c"
REVIEW = "f4fa5cbbe887152cb92ccfaac143bc1c4629e7c46e24f5dd83724b7b158b15d3"
ORDERED = "602a065287db2f347f511444a1c9e043089ba83010a65bc948c29a7a71493537"


def diagnostic():
    methods, setup = chat.methods(chat.typed.expression_engine.BINARY)
    extra = chat.comparisons(methods)
    data = trial.run(extra=True)
    pairs = trial.pairs()
    expected = evaluate.validate(pairs, old.pinned("event_keys.json", evaluate.KEY))
    original = json.loads((replay.ROOT/"results/event_grade.json").read_bytes())
    prior = json.loads((replay.ROOT/"results/event_replay.json").read_bytes())
    results = {}
    for name in ("joint", *extra):
        method = extra.get(name, methods["joint"])
        result = replay.replay(method)
        if name == "joint":
            for writer in ("earlier", "recent", "typed"):
                for mode in ("split", "removed", "joined"):
                    if result[writer][mode]["digest"] != prior["results"]["joint"][writer][mode]["digest"]:
                        raise ValueError("Earlier outcomes changed")
        rows = data["runs"]["split"][name]
        # Use the strict decoder only. The independent review is not reusable
        # for new replies on an already opened dataset.
        mapping = {old.code(s): replay.loss.public_chat.extract(s) for r in rows for s in r["replies"]}
        strict = grade.local("split", json.loads(json.dumps(rows)), pairs, expected, mapping, method.base.old.index)
        if name == "joint" and strict["strict"] != original["split"][name]["strict"]:
            raise ValueError("Original evaluation changed")
        marks = {k: strict[k] for k in ("strict", "operands", "owners")}
        result["opened"] = dict(**marks, first=strict["strict_first"],
                                **evaluate.support(rows, pairs, expected, marks))
        results[name] = result
    return dict(fits=chat.model.PIN, inputs=trial.INPUT, setup=setup, runs=results)


def pairs():
    rows = old.pinned("event_second.json", INPUT)
    if [r["id"] for r in rows] != list(range(1, 13)) or any(len(r["conversations"]) != 2 for r in rows):
        raise ValueError("Expected twelve paired conversations")
    return [p for r in rows for p in r["conversations"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("diagnostic", "pairs", "run", "grade"))
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        if args.action == "diagnostic":
            result = diagnostic()
        elif args.action == "run":
            result = trial.run(pairs(), extra=True, pin=INPUT)
        elif args.action == "pairs":
            result = pairs()
        else:
            result = evaluate.score(*grade.trial.load(args.directory), alternate=sys.modules[__name__])
        print(json.dumps(result, sort_keys=True, indent=2 if args.action in ("grade", "diagnostic") else None))
