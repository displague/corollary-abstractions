"""Freeze first, then compare requested programs and the whole chat on unchanged inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import torch

from operation_program import Program, Python
import operation_trial as old
import public_chat as public
import requested_program as reader
import requested_score as score
import role_chat
import train_requested as training
from word_blind import CASES, PAIRS


def execute(sample, choice):
    if sample is None or choice is None:
        return None
    return Program.decode(choice).execute(sample[0].values, Python)


def agreement(votes):
    return votes[0] if len(set(votes)) == 1 else None


def same_facts():
    """Post-hoc subset. Byte-identical text preceding the last sentence."""
    import re
    def prefix(raw):
        starts = list(re.finditer(r"[.!?]\s+(?=\S)", raw))
        return raw[:starts[-1].end()] if starts else None
    bodies = {k: prefix(raw) for k, raw, _, _ in CASES}
    return [(a, b) for a, b in PAIRS if bodies[a] and bodies[a] == bodies[b]]


def ref_score(ref, field):
    # The shared public prompt accepts Booleans. A Boolean cannot answer a count.
    replies = {key: row[field] for key, row in ref["predictions"].items()}
    boolean = {key for key, value in replies.items() if value in ("true", "false")}
    metrics = score.fresh(CASES, PAIRS, None,
                          {k: None if k in boolean else v for k, v in replies.items()})
    controls = {key for key, _, _, gold in CASES if gold is None}
    metrics["wrong_type"] = wrong = len(boolean - controls)
    metrics["wrong"] += wrong
    metrics["answered"] += wrong
    metrics["abstain"] -= wrong
    metrics["boolean_controls"] = len(boolean & controls)
    metrics["control_silent"] -= metrics["boolean_controls"]
    return metrics


class Candidate(role_chat.Candidate):
    def __init__(self, models):
        super().__init__()
        self.voters = tuple(models[f"words-{seed}"] for seed in reader.SEEDS)

    def reply(self, raw):
        prior = super().reply(raw)
        if prior is not None:
            return prior
        sample = reader.prepare(raw)
        if sample is None:
            return None
        choice = agreement([m.predict(sample) for m in self.voters])
        answer = execute(sample, choice)
        if answer is None:
            return None
        op, left, right = choice
        values = sample[0].values
        return str(answer), (f"My readers proposed {values[left]} {'+−×÷'[op]} {values[right]} "
                             f"using amounts {left+1} and {right+1}. I may have read the question incorrectly.")


def constrained(model, samples):
    """Diagnostic only. Rerank legal count results, allowing the possibility of no program."""
    for start in range(0, len(samples), reader.BATCH):
        part = samples[start:start+reader.BATCH]
        scores = model(*reader.encode(part, model.vocab, model.arm))
        for sample, row in zip(part, scores.flatten(1), strict=True):
            for index in row.argsort(descending=True).tolist():
                if not row[index].isfinite():
                    yield None
                    break
                op, pair = divmod(index, reader.SLOTS**2)
                choice = (op, *divmod(pair, reader.SLOTS))
                value = execute(sample, choice)
                if value is not None and value >= 0:
                    yield choice
                    break
            else:
                yield None


def predictions(questions, models, first):
    rows = [reader.prepare(q) for q in questions]
    supported = [s for s in rows if s is not None]

    def align(seq):
        outputs = iter(seq)
        result = [next(outputs) if r is not None else None for r in rows]
        if list(outputs):
            raise ValueError("Unexpected extra output")
        return result

    columns = dict(absolute=align((1, 0, 1) if t.values[0] >= t.values[1] else (1, 1, 0)
                                  for t, _ in supported),
                   sum=align([(0, 0, 1)]*len(supported)))
    for name, model in models.items():
        columns[name] = align(model.predict_many(supported))
        if model.arm == "words":
            columns[f"nonnegative-{model.seed}"] = align(constrained(model, supported))
    for name, model in first.items():
        if not model.blind:
            columns[f"first-{model.seed}"] = align(model.predict_many([t for t, _ in supported]))
    for arm in ("words", "context", "shape", "nonnegative", "first"):
        votes = zip(*(columns[f"{arm}-{seed}"] for seed in reader.SEEDS), strict=True)
        columns[arm] = [agreement(v) for v in votes]
    for name, choices in columns.items():
        yield name, choices, [execute(s, c) for s, c in zip(rows, choices, strict=True)]


def fresh_answers(chat):
    results, times = {}, []
    for key, q, *_ in CASES:
        chat.reply("reset")
        start = perf_counter()
        reply = chat.reply(q)
        times.append(1000*(perf_counter()-start))
        value = public.extract(reply)
        results[key] = None if value is None else str(value)
    return dict(metrics=score.fresh(CASES, PAIRS, None, results), replies=results,
                **public.distribution(times))


def compare(models, training_rows, held):
    raw = Path(__file__).with_name("word_blind.py").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != "974fdd627d2fef68800f1c9b1d6198545dea7cf042e0bc25fb2913eb1cc071b8":
        raise ValueError("Changed sealed questions or pairing")
    score.validate(CASES, PAIRS)
    first, _ = old.models(old.WEIGHTS, json.loads(old.RECORD.read_bytes())["weights"])
    svamp = public.cases("SVAMP")
    fresh = [q for _, q, _, _ in CASES]
    keys = [k for k, *_ in CASES]
    seen = {reader.prepare(q)[0].words for q, _ in training_rows+held}
    seen.update(t.words for t, _ in old.dataset()[0])
    seen.update(reader.prepare(q)[0].words for q, _ in svamp)
    if any((s := reader.prepare(q)) and s[0].words in seen for q in fresh):
        raise ValueError("Masked overlap with fresh questions")
    output = dict(cases=sha256(json.dumps(CASES).encode()).hexdigest(),
                  svamp_source=public.PINS["SVAMP"][2], fresh={}, public={}, decisions={})
    matched = same_facts()
    gold = {k: p for k, _, p, _ in CASES}
    for name, choices, values in predictions(fresh, models, first):
        programs, answers = dict(zip(keys, choices, strict=True)), dict(zip(keys, values, strict=True))
        output["fresh"][name] = score.fresh(CASES, PAIRS, programs, answers)
        output["fresh"][name]["same_facts"] = len(matched)
        output["fresh"][name]["same_facts_exact"] = sum(programs[a] == gold[a] and programs[b] == gold[b]
                                                          for a, b in matched)
        output["decisions"][name] = programs
    for name, choices, values in predictions([q for q, _ in svamp], models, first):
        stats = score.public(svamp, choices, values)
        equations = list(old.equations())
        aligned = 0
        for (q, gold), pred, value, equation in zip(svamp, choices, values, equations, strict=True):
            if value == gold:
                op, i, j = pred
                vals = reader.prepare(q)[0].values
                aligned += old.expression(op, vals[i], vals[j]) == equation
        output["public"][name] = dict(**stats, equation_hits=aligned)
        print(name, stats["right"], stats["wrong"], output["fresh"][name]["pair_exact"], flush=True)
    ref = json.loads((public.WEIGHTS/"requested_reference.json").read_bytes())
    prior = json.loads((public.WEIGHTS/"long_reference.json").read_bytes())
    if (ref["files"] != prior["files"] or ref["cases"] != output["cases"]
            or ref["instruction"] != prior["instruction"]):
        raise ValueError("Changed reference")
    for field in ("value", "last"):
        output[field] = ref_score(ref, field)
    chat = role_chat.Chat()
    chat._load()
    chat.problems._models()
    output["default"] = fresh_answers(chat)
    chat = role_chat.Chat(profile="reuse", candidate=Candidate(models))
    chat._load()
    chat.problems._models()
    output["candidate"] = fresh_answers(chat)
    print("reference", output["value"])
    print("candidate", output["candidate"]["metrics"])
    return output


def stable(output):
    return {**output, **{k: {name: row for name, row in output[k].items() if not name.endswith("_ms")}
                         for k in ("default", "candidate")}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path)
    group.add_argument("--routed", type=Path)
    group.add_argument("--check", type=Path, nargs="?", const=public.WEIGHTS/"requested_trial.json")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        models, data, held = training.load()
        if args.routed:
            result = role_chat.measure(True, factory=lambda: Candidate(models))
            print(result["overall"], result["retention"])
        else:
            result = compare(models, data, held)
    if args.check:
        expected = json.loads(args.check.read_bytes())
        if stable(expected) != stable(json.loads(json.dumps(result))):
            raise ValueError("Changed replay")
    else:
        with (args.out or args.routed).open("x", encoding="utf8", newline="\n") as stream:
            json.dump(result, stream, sort_keys=True)
            stream.write("\n")
