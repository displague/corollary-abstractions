"""Public, script and previous conversation replays. New histories are captured separately."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_chat as chat
import typed_grade as grade
from typed_replay import baseline, capture, histories, loss, old, plain, ROLE, ROOT, score, timing


def session(reader, lines):
    row = capture.session(reader, lines)
    row["link"] = getattr(reader.candidate, "link", None)
    return row


def retained(method, pairs, truth, expected):
    reader = chat.factory(method)
    with patch.object(chat.typed, "factory", return_value=reader):
        return histories(method.base, pairs, truth, expected)


def statuses(values, expected):
    numbers = [None if isinstance(v, str) else v for v in values]
    return grade.marks(numbers, expected)


def typed_history(method, pairs, expected):
    reader = chat.factory(method)
    result = {}
    for mode, schedule in capture.schedules(pairs).items():
        rows = [session(reader, lines) for lines in schedule]
        values = [loss.public_chat.extract(r["replies"][-1]) for r in rows]
        sources, named = [], []
        decisions = Counter()
        for i, (lines, row, y) in enumerate(zip(schedule, rows, expected, strict=True), 1):
            # The original grader compares JSON paths. Normalize in-memory
            # tuples exactly as the standalone capture and grading commands do.
            trace = json.loads(json.dumps(row["traces"][-1]))
            if trace and values[i-1] != trace["total"]:
                raise ValueError("Visible answer differs from recorded evidence")
            if row["link"]:
                decisions[row["link"]["decision"]] += 1
            if mode != "removed" and grade.sources(trace, lines, y, method.base.old.index):
                sources.append(i)
                if y["owner"] and trace["people"] == [y["owner"].lower()]*2:
                    named.append(i)
        openings = grade.numbers(rows, loss.public_chat.extract, 0)[0] if mode == "split" else []
        first = [i for i, v in enumerate(openings, 1) if v is not None]
        result[mode] = dict(**statuses(values, expected), first=first, sources=sources, named=named,
                            decisions=dict(decisions), timing=timing(rows),
                            digest=ROLE._digest([dict(r, ns=None) for r in rows]))
    return result


def replay(method):
    with patch.object(baseline.boundary, "factory", chat.factory):
        public, _, _ = baseline.public(method)
    prior = json.loads((ROOT/"results/typed_replay.json").read_bytes())["runs"]["words"]
    for arm in ("default", "candidate"):
        if (public["report"]["overall"][arm]["outputs_sha256"] != prior["report"]["overall"][arm]["outputs_sha256"]
                or public["traces"] != prior["traces"]):
            raise ValueError("Different public answers or evidence")
    a = old.labels(old.fresh.rows(), old.pinned("inventory_context_keys.json", old.KEY))
    b = score.key(old.pinned("count_source_blind.json", score.INPUT), old.pinned("count_source_keys.json", score.KEY))
    pairs = grade.trial.pairs()
    keys = grade.labels(pairs, old.pinned("typed_keys.json", grade.KEY))
    earlier = retained(method, old.fresh.schedule(), *a)
    recent = retained(method, capture.pairs(ROOT/"count_source_blind.json"), *b)
    typed = typed_history(method, pairs, keys)
    reader = chat.factory(method)
    controls = [capture.session(reader, [text]) for _, text, _ in loss.CASES]
    older = [dict(digest=ROLE._digest(dict(r, ns=None)), value=str(loss.public_chat.extract(r["replies"][0])))
             for r in controls]
    if older != prior["older"]:
        raise ValueError("Changed earlier standalone controls")
    if method.name == "frozen":
        ref = json.loads((ROOT/"results/typed_grade.json").read_bytes())
        for mode in typed:
            if (typed[mode]["codes"] != ref[mode]["words"]["strict"]["codes"]
                    or typed[mode]["sources"] != ref[mode]["words"]["operands"]
                    or earlier[mode]["digest"] != prior["earlier"][mode]["digest"]
                    or recent[mode]["digest"] != prior["recent"][mode]["digest"]):
                raise ValueError("Old outcomes changed")
        if public["report"]["scripts"] != prior["report"]["scripts"]:
            raise ValueError("Script baseline changed")
    return dict(public=public, earlier=earlier, recent=recent, typed=typed,
                controls=ROLE._digest(older))


def run(library):
    methods, setup = chat.methods(library)
    results = {}
    for name, method in methods.items():
        results[name] = replay(method)
        print(name, file=sys.stderr, flush=True)
    for name in (*chat.BACKENDS, "torch"):
        a, b = results["joint"], results[name]
        if a["public"]["report"]["scripts"] != b["public"]["report"]["scripts"]:
            raise ValueError("Changed script")
        for writer in ("earlier", "recent", "typed"):
            for mode in ("split", "removed", "joined"):
                if a[writer][mode]["digest"] != b[writer][mode]["digest"]:
                    raise ValueError("Different history")
    return dict(setup=setup, weights=chat.model.PIN, results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(chat.typed.expression_engine.BINARY), indent=2, sort_keys=True))
