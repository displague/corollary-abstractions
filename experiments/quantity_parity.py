"""Gate for ADR 0089. Compare every voter, then their joint agreement."""
import json
from random import Random
from time import perf_counter

import torch

from quantity_literals import NUM, Text, parse
from quantity_native import TOLERANCE, close_call, decisions
import quantity_reader as reader


def load():
    return [reader.load(reader.DIRECTORY/f"mixed-{seed}.pt") for seed in reader.SEEDS]


def samples(synthetic):
    if synthetic:
        rng = Random(89)
        prior = None
        for n in range(1, 129):
            indices = set(rng.sample(range(n), rng.randint(1, min(10, n))))
            words = tuple(NUM if i in indices else rng.choice(("more", "you", "boxes", "žluť", "and"))
                          for i in range(n))
            text = Text(words, tuple(rng.randrange(0, 10) for _ in indices))
            yield ("synthetic", text, prior if n % 3 else None)
            prior = text
        return

    import public_chat
    for raw, _ in public_chat.cases("SVAMP"):
        if (text := parse(raw)) is not None:
            yield ("SVAMP", text, None)
    for name in ("quantity_dialogues", "quantity_round2"):
        scripts = json.loads((reader.DIRECTORY.parent/f"{name}.json").read_bytes())
        if name == "quantity_dialogues":
            scripts = scripts["chains"]
        for script in scripts:
            prior = None
            for row in script:
                if (text := parse(row["text"])) is not None:
                    yield (name, text, prior)
                    prior = text


def reference(models, text, prior):
    cols = reader.batch([(text, prior)], models[0].vocab)
    return [torch.cat(model(*cols), dim=1)[0].tolist() for model in models]


def compare(engine, *, synthetic=False, controls=None):
    start = perf_counter()
    stats = {}
    for group, text, prior in samples(synthetic):
        row = stats.setdefault(group, dict(inputs=0, raw_mismatches=0, final_mismatches=0,
                                           max_error=0., references=0, controls={}))
        row["inputs"] += 1
        baseline = reference(engine.models, text, prior)
        native = engine.logits(text, prior)
        expected = decisions(baseline, text, prior)
        final = engine.votes(text, prior)
        row["references"] += any(close_call(r, text, prior) for r in native)
        for name, batch in [("native", native), *((name, reference(models, text, prior))
                                                  for name, models in (controls or {}).items())]:
            error = max(abs(a-b) for x, y in zip(baseline, batch, strict=True) for a, b in zip(x, y, strict=True))
            observed = decisions(batch, text, prior)
            misses = sum(a != b for a, b in zip(expected, observed, strict=True))
            if name == "native":
                row["max_error"] = max(row["max_error"], error)
                row["raw_mismatches"] += misses
                row["final_mismatches"] += sum(a != b for a, b in zip(expected, final, strict=True))
                if error > TOLERANCE or final != expected:
                    raise ValueError(f"Native discrepancy on {group} at {row['inputs']}")
            else:
                control = row["controls"].setdefault(name, dict(max_error=0., mismatches=0))
                control["max_error"] = max(control["max_error"], error)
                control["mismatches"] += misses
    if (not stats or engine.fallbacks != sum(g["references"] for g in stats.values())
            or engine.calls == engine.fallbacks):
        raise ValueError("Native forward path not verified")
    return dict(groups=stats, seconds=round(perf_counter()-start, 4))
