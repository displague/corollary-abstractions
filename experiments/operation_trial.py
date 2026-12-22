"""Offline first-step experiment. This is never a general chat route."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import time

import torch

import operation_data as data
import operation_reader as reader
from operation_probes import PROBES
from operation_program import Program, Python, Rust
from public_chat import cases
from quantity_literals import parse


RESULTS = Path(__file__).resolve().parent / "results"
WEIGHTS = RESULTS / "operation-readers"
RECORD = RESULTS / "operation_trial.json"
SEEDS = (11, 23, 47)


def dataset():
    svamp = [(parse(q), a) for q, a in cases("SVAMP")]
    if len(svamp) != 1000 or any(not t or len(t.values) < 2 for t, _ in svamp):
        raise ValueError("SVAMP inputs changed")
    train, held, counts = data.partition(data.source(), {t.words for t, _ in svamp})
    other = {t.words for t, _ in train + held + svamp}
    fresh = {parse(q).words for _, q, _, _ in PROBES}
    if other & fresh or len(fresh) != len(PROBES):
        raise ValueError("Probe overlap")
    return train, held, svamp, counts


def variants():
    for seed in SEEDS:
        for blind in (False, True):
            name = f"{'blind' if blind else 'words'}-{seed}"
            yield name, seed, blind


def fit(train, directory):
    directory.mkdir(exist_ok=True, parents=True)
    if any((directory/f"{name}.pt").exists() for name, _, _ in variants()):
        raise FileExistsError("Keep prior fits. Choose a fresh --directory.")
    for name, seed, blind in variants():
        start = time.perf_counter()
        model = reader.train(train, seed, blind=blind)
        path = directory/f"{name}.pt"
        reader.save(model, path)
        print(name, round(time.perf_counter()-start, 3), "seconds", path.stat().st_size,
              sha256(path.read_bytes()).hexdigest(), flush=True)


def models(directory, expected=None):
    result, manifest = {}, {}
    for name, seed, blind in variants():
        path = directory/f"{name}.pt"
        digest = sha256(path.read_bytes()).hexdigest()
        if expected is not None and expected[name]["sha256"] != digest:
            raise ValueError(f"Checkpoint mismatch for {name}")
        model = reader.load(path)
        if (model.seed, model.blind) != (seed, blind):
            raise ValueError(f"Unexpected reader metadata for {name}")
        manifest[name] = dict(sha256=digest, bytes=path.stat().st_size,
                              parameters=sum(p.numel() for p in model.parameters()))
        result[name] = model
    return result, manifest


def equations():
    # Evaluation only, after cases() checked the source digest.
    import re
    from fractions import Fraction
    from public_chat import DATA
    for row in json.loads((DATA/"SVAMP.json").read_bytes()):
        m = re.fullmatch(r"\( ([0-9.]+) ([-+*/]) ([0-9.]+) \)", row["Equation"])
        yield expression("+-*/".index(m[2]), Fraction(m[1]), Fraction(m[3])) if m else None


def expression(op, a, b):
    if op in (0, 2) and a > b:
        a, b = b, a
    return op, a, b


def run(text, choice, rust):
    if choice is None:
        return None
    program = Program.decode(choice)
    result = program.execute(text.values, Python)
    if result != program.execute(text.values, rust):
        raise ValueError("Executors disagree")
    return result


def selections(texts, controls, readers):
    columns = {"product": [(2, 0, 1)]*len(texts),
               "subtract": [(1, 0, 1)]*len(texts),
               "reversed": [(1, 1, 0)]*len(texts),
               "absolute": [(1, 0, 1) if t.values[0] >= t.values[1] else (1, 1, 0) for t in texts],
               "mode": [controls.mode(t) for t in texts],
               "bag": [controls.bag(t) for t in texts]}
    for name, model in readers.items():
        columns[name] = model.predict_many(texts)
    votes = zip(*(columns[f"words-{s}"] for s in SEEDS), strict=True)
    columns["unanimous"] = [v[0] if len(set(v)) == 1 else None for v in votes]
    return columns


def score(texts, answers, choices, rust, *, targets=None, mode=None, pairs=None, formulas=None):
    totals = Counter()
    groups = defaultdict(list)
    for k, (text, gold, pred) in enumerate(zip(texts, answers, choices, strict=True)):
        value = run(text, pred, rust)
        totals["total"] += 1
        totals["selected"] += pred is not None
        totals["invalid_division"] += pred is not None and value is None
        totals["numeric_hits"] += value == gold
        totals["wrong_number"] += value is not None and value != gold
        if formulas is not None:
            totals["single_step"] += formulas[k] is not None
            if value == gold:
                op, i, j = pred
                same = expression(op, text.values[i], text.values[j]) == formulas[k]
                totals["matching_equation"] += same
                totals["other_single_step"] += not same and formulas[k] is not None
                totals["multi_step_hit"] += formulas[k] is None
        if targets is None:
            continue
        target = targets[k]
        op, i, j = target
        exact = pred == target
        totals["exact"] += exact
        totals["incidental"] += value == gold and not exact
        totals["operation"] += pred is not None and pred[0] == op
        totals["arguments"] += pred is not None and set(pred[1:]) == {i, j}
        totals["reverse"] += i > j
        totals["reverse_exact"] += i > j and exact
        totals["against_mode"] += target != mode[k]
        totals["against_mode_exact"] += target != mode[k] and exact
        if pairs is not None:
            totals["with_distractor"] += len(text.values) > 2
            totals["with_distractor_exact"] += len(text.values) > 2 and exact
            groups[pairs[k]].append((exact, value == gold, gold < 0))
    if groups:
        if any(len(pair) != 2 for pair in groups.values()):
            raise ValueError("Incomplete pairs")
        for pair in groups.values():
            totals["pairs"] += 1
            totals["pair_exact"] += all(e for e, _, _ in pair)
            totals["pair_numeric"] += all(h for _, h, _ in pair)
            totals["signed_pair_exact"] += any(n for _, _, n in pair) and all(e for e, _, _ in pair)
    return dict(totals)


def evaluate(train, held, svamp, readers, rust):
    controls = data.Controls(train)
    pairs, questions, programs, numbers = zip(*PROBES, strict=True)
    probes = list(zip(map(parse, questions), programs, strict=True))
    report = {}
    for name, rows in (("held", held), ("fresh", probes), ("svamp", svamp)):
        texts, labels = zip(*rows, strict=True)
        columns = selections(texts, controls, readers)
        if name == "svamp":
            options = dict(formulas=list(equations()))
            answers = labels
        else:
            options = dict(targets=labels, mode=columns["mode"])
            answers = tuple(run(t, p, rust) for t, p in rows)
            if name == "fresh":
                if answers != numbers:
                    raise ValueError("Probe answer mismatch")
                options["pairs"] = pairs
                report["probe_programs"] = columns
        report[name] = {key: score(texts, answers, column, rust, **options)
                        for key, column in columns.items()}
        for seed in SEEDS:
            def hits(key):
                return {k for k, p in enumerate(columns[f"{key}-{seed}"])
                        if (run(texts[k], p, rust) == answers[k] if name == "svamp" else p == labels[k])}
            full, blind = hits("words"), hits("blind")
            report[name][f"words-{seed}"].update(gained=len(full-blind), lost=len(blind-full))
    return report


def differential(rust):
    from itertools import product
    from operation_program import INVALID, LIMIT
    values = (INVALID-1, INVALID, -2, -1, 0, 1, 2, 3, 4, 6, 7, LIMIT, LIMIT+1, -INVALID-1, -INVALID,
              1 << 64, True, 1.0)
    checked = 0
    for inputs in product(values, repeat=3):
        for name in ("calculate", "transition"):
            if getattr(Python, name)(*inputs) != getattr(rust, name)(*inputs):
                raise ValueError(f"Mismatch in {name}{inputs}")
            checked += 1
    return checked


def shadow(rust):
    from dialogue import Chat
    from operation_program import EMPTY, Proposal, Tag
    from whole_chat import CASES, exercise

    traces = {}
    for case in CASES:
        if case.name not in ("relay_first", "relay_second"):
            continue
        chat = Chat(participants=True)
        old = EMPTY
        steps = []
        for k, turn in enumerate(case.turns[:2]):
            reply = chat.reply(turn)
            store = chat.concepts.instances
            last = store.last
            claim = last.claim
            if (case.expected[k] not in reply or claim.act != "assert" or claim.text != turn
                    or (claim.owner, claim.name, claim.unit) != ("lina", "zafret", "beads")):
                raise ValueError("Role or evidence mismatch")
            tag = Tag.REPORT if claim.speaker else Tag.ASSERTION
            proposed = Proposal(tag, claim.amount, claim.text, claim.speaker)
            new = proposed.apply(old, rust)
            if new != proposed.apply(old, Python) or new != store.facts[claim.owner, claim.name].amount:
                raise ValueError("Chat and shadow differ")
            listener = getattr(last, "listener", None)
            if k and (not listener or new == claim.amount):
                raise ValueError("Report did not distinguish an unconditional write")
            steps.append(dict(before=old, after=new, proposed=claim.amount, tag=tag.name,
                              owner=claim.owner, object=claim.name, unit=claim.unit,
                              speaker=claim.speaker, listener=listener, evidence=claim.text))
            old = new
        traces[case.name] = steps
    if len(traces) != 2:
        raise ValueError("Missing relay")
    prior = json.loads((RESULTS/"whole_chat.json").read_bytes())["profiles"]["reuse"]["rounds"][0]
    replay = exercise("reuse")
    for key in ("trace", "codes", "changed_capacity", "reset_failures", "local_toggle"):
        if prior[key] != replay[key]:
            raise ValueError(f"Existing chat changed at {key}")
    return dict(relays=traces, chat_digest=replay["trace"], scripts=len(CASES))


def inspect(question, readers):
    text = parse(question)
    if not text or len(text.values) < 2:
        return {"status": "unsupported"}
    choices = [readers[f"words-{seed}"].predict(text) for seed in SEEDS]
    votes = {}
    for seed, choice in zip(SEEDS, choices, strict=True):
        p = Program.decode(choice)
        votes[seed] = dict(**p.inspect(text), result=p.execute(text.values, Python))
    return dict(status="unverified first step", agree=len(set(choices)) == 1, votes=votes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--train", action="store_true", help="Fit six new checkpoints")
    action.add_argument("--record", type=Path, help="Write a new score file without overwriting")
    action.add_argument("--check", type=Path, nargs="?", const=RECORD, help="Verify scores and hashes")
    action.add_argument("--inspect", metavar="QUESTION", help="Show unverified votes in Python")
    parser.add_argument("--directory", default=WEIGHTS, type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.inspect is not None:
        readers, _ = models(args.directory)
        print(json.dumps(inspect(args.inspect, readers), indent=2))
        return
    train, held, svamp, counts = dataset()
    if args.train:
        fit(train, args.directory)
        return
    expected = json.loads(args.check.read_bytes()) if args.check else None
    readers, manifest = models(args.directory, expected["weights"] if args.check else None)
    rust = Rust()
    result = dict(split=counts, weights=manifest, differential=differential(rust), shadow=shadow(rust),
                  **evaluate(train, held, svamp, readers, rust))
    serialized = json.dumps(result, indent=2, sort_keys=True)
    if args.check:
        if json.loads(serialized) != expected:
            raise ValueError("Operation trial differs")
        print("All scores, traces and checkpoint digests match.")
    else:
        with args.record.open("x", encoding="utf8", newline="\n") as out:
            out.write(serialized+"\n")
        print(args.record)


if __name__ == "__main__":
    main()
