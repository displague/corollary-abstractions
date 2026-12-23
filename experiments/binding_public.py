"""Opened two-turn SVAMP comparison and separate crossed consistency test.

Predictions before measurement, as in BINDING.md. Full should gain at
least 15 hits over wide, ten over hidden, add at least ten new errors
and trail numeric Qwen. Expect at least eight exact operand changes
out of 56, three more than hidden and one more than repeated and
broken. Require the old transcript, the old crossed decisions and
full/typed parity. These are opened diagnostics, not a fresh benchmark.

Run python -B experiments/binding_public.py from the checkout root.
Only the 1,000 original histories count toward public accuracy and time.
The extra crossings have their own clocks. Native counters exclude setup.
Full pools its three single-voter readouts and joint calculation variant.
Calls, fallbacks and recomputed count rows. Close counts whole batches
retried at pair selection, independently of the individual vote guards.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import turn_public as public


METHODS = ("wide", "first", "last", "full", "repeat", "hidden", "broken", "generated",
           "typed", "full-11", "full-23", "full-47", "joint")
POOLED = ("full", "full-11", "full-23", "full-47", "joint")
PINS = {
    "width": "b72ce1182c7c174ad8ccc1f6d7e2a1837397e9953f4816930b9dbdc92e725595",
    "cross": "4dabc64b51ff906d55fc94a2f668578265c470a14854a3bb068daf9bd1e859fa",
    "reference": "4feda4048728e1d3f65d7b6b14b2681bc81a4a0e27f8c8fe22aac33f68661cc5",
}


def prior(name):
    text = (Path(__file__).with_name("results")/f"turn_{name}.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PINS[name]:
        raise ValueError("Changed earlier receipt")
    record = json.loads(text)
    if record["source"] != public.public.PINS["SVAMP"][2]:
        raise ValueError("Different SVAMP source")
    return record


def snapshot(panels):
    return {arm: (p.infer.calls, p.infer.fallbacks, p.infer.recomputed, p.close[0])
            for arm, p in panels.items()}


def capture(chats, panels, session, runs, histories):
    """One rotation per history. Take deltas separately for the two schedules."""
    before = snapshot(panels)
    start = len(runs["wide"])
    for i, lines in enumerate(histories, start):
        pos = i % len(METHODS)
        for name in METHODS[pos:]+METHODS[:pos]:
            runs[name].append(session(chats[name], lines))
    totals = {}
    for arm, now in snapshot(panels).items():
        calls, fallbacks, recomputed, close = (a-b for a, b in zip(now, before[arm], strict=True))
        names = POOLED if arm == "full" else (arm,)
        sizes = [step["pairs"] for name in names for row in runs[name][start:]
                 for step in row["decisions"] if step and "pairs" in step]
        if (any(type(n) is not int or not 1 <= n <= 45 for n in sizes)
                or calls != sum(sizes) or not (0 <= fallbacks <= recomputed <= calls)
                or fallbacks == calls or not 0 <= close < len(sizes)):
            raise ValueError("Insufficient native execution")
        totals[arm] = dict(calls=calls, fallbacks=fallbacks, recomputed=recomputed, batches=len(sizes), close=close)
    return totals


def selection(rows, pairs, order, cases, targets, choices):
    """Count correct addresses even when the subsequent calculation declines."""
    import turn_cross as cross

    values = [cross.parse(a).values for a, _ in pairs]
    guesses, outcomes, multiple = {}, Counter(), Counter()
    for row, (i, j) in zip(rows, order, strict=True):
        step = row["decisions"][-1] or {}
        pair = guesses[i, j] = step.get("pair")
        if not step.get("allowed"):
            if pair is not None or choices[i, j] is not None:
                raise ValueError("Selection without admission")
            continue
        n = len(values[i])
        if "pairs" in step and step["pairs"] != n*(n-1)//2:
            raise ValueError("Wrong proposal count")
        if (pair is None) != (step["outcome"] == "pair tie") or (pair is not None and
                (len(pair) != 2 or not all(type(p) is int for p in pair) or not 0 <= pair[0] < pair[1] < n)):
            raise ValueError("Missing or invalid proposal")
        plan = step.get("choice")
        if (plan is not None) != (step["stage"] == "program") or (
                plan is not None and tuple(sorted(plan[1:])) != pair):
            raise ValueError("Changed pair before execution")
        if choices[i, j] is not None and choices[i, j] != plan:
            raise ValueError("Changed program after selection")
        if i != j:
            continue
        outcomes[step["outcome"]] += 1
        key = targets[i].target
        if n >= 3 and key is not None and max(key[1:]) < n:
            multiple["admitted"] += 1
            if pair is not None:
                correct = pair == tuple(sorted(key[1:]))
                multiple["chosen"] += 1
                multiple["correct"] += correct
                multiple["correct_without_execution"] += choices[i, j] is None and correct

    # Use the same exclusions as the full-program test. Replacing each key
    # with addition before filtering would change which crossings are legal.
    changed = defaultdict(Counter)
    for i, j in cases:
        keys = targets[i].target, targets[j].target
        if cross.exclusion(keys, (values[i], values[j])):
            continue
        kind = cross.relation(*keys)
        if kind in ("operands", "both"):
            expected = tuple(tuple(sorted(k[1:])) for k in keys)
            actual = tuple(guesses[h, q] for h in (i, j) for q in (i, j))
            changed[kind]["pairs"] += 1
            changed[kind].update(cross.check(expected, actual))
    return dict(outcomes=outcomes, multiple=multiple, crossed=changed)


def crossing(rows, pairs, order, cases, targets, frozen):
    import turn_cross as cross

    choices = {}
    for row, (i, j) in zip(rows, order, strict=True):
        body = pairs[i][0]
        public._validate(row, [body, pairs[j][1]], False)
        if row["replies"][0] != rows[i]["replies"][0]:
            raise ValueError("Changed setup reply")
        choices[i, j] = cross.selected(row, body, cross.parse(body).values)
    report = cross.compare(cases, pairs, targets, choices)
    if any(report[k] != frozen[k] for k in ("excluded", "unique_rows", "unique_groups")):
        raise ValueError("Changed crossed denominators")
    return choices, dict(decisions=public.history.digest(list(choices.values())), contrasts=report["contrasts"])


def evaluate(pairs, labels, cases, order, runs):
    import turn_operands as operands

    wide = operands.wide
    frozen = prior("width")["results"]["turn"]
    previous = prior("cross")["methods"]["turn"]
    targets, _ = wide.equations.public_rows()
    eligible = [any(wide.candidates([a], b, wide.SLOTS)) for a, b in pairs]
    reports = {}
    for name in METHODS:
        rows = runs[name]
        original = rows[:len(pairs)]
        scores = public.score(original, pairs, labels, fallback=wide.trial.grade.FALLBACK)
        change = wide.attribution(original, scores, frozen["public"], targets, pairs)
        # Only wide has an earlier transcript. For the others independently
        # reconcile the exact count against the freshly executed plans.
        expected = frozen if name == "wide" else dict(public={}, evidence=change)
        audit = operands.audit(pairs, labels, original, expected, targets)
        choices, crossed = crossing(rows, pairs, order, cases, targets, previous)
        if name == "wide" and any(crossed[k] != previous[k] for k in crossed):
            raise ValueError("Changed original crossed decisions")
        crossed["timing"] = public.timing(rows[len(pairs):])
        reports[name] = dict(public=scores, change=change, routes=public.routes(original, eligible),
                             total=audit["total"], multiple=audit["multiple"], crossed=crossed)
        if name != "wide":
            reports[name]["selection"] = selection(rows, pairs, order, cases, targets, choices)
    return reports


def run():
    import binding_reader as reader
    import turn_cross as cross

    pairs, labels, controls = public.schedule()
    cases, order = cross.schedule(pairs)
    frozen = prior("cross")
    reference = prior("reference")
    if (reference["schedule"] != public.history.digest(pairs) or reference["controls"] != controls
            or frozen["order"] != public.history.digest(order) or len(cases) != frozen["pairs"]
            or len(order) != frozen["histories"]):
        raise ValueError("Changed public schedule")

    methods, setup = reader.compose()
    start = perf_counter_ns()
    chats = {name: reader.factory(methods[name]) for name in METHODS}
    for instance in chats.values():
        instance._load()
        instance.problems._models()
        if instance.reader != "loaded" or instance.problems.status != "loaded" or instance.profile != "reuse":
            raise ValueError("Different profile")
        instance.reply(cross.trial.loss.whole_chat.QUESTION)
    panels = {a: methods[a] for a in reader.fit.ARMS}
    if any(methods[k].infer is not panels["full"].infer or methods[k].close is not panels["full"].close
           for k in POOLED):
        raise ValueError("Changed pooling of proposal counters")
    runs = {name: [] for name in METHODS}
    setup = dict(setup, warmup_ms=(perf_counter_ns()-start)/1e6)
    diagonal = capture(chats, panels, cross.trial.session, runs, pairs)
    extra = [[pairs[i][0], pairs[j][1]] for i, j in order[len(pairs):]]
    crossed = capture(chats, panels, cross.trial.session, runs, extra)
    cross.trial.capture.equal_runs(runs["full"], runs["typed"])
    reports = evaluate(pairs, labels, cases, order, runs)
    crossing_meta = {k: frozen[k] for k in ("order", "pairs", "histories")}
    crossing_meta.update({k: frozen["methods"]["turn"][k] for k in ("excluded", "unique_rows", "unique_groups")})
    return dict(**reference, fits=reader.PIN, setup=setup, crossing=crossing_meta, methods=reports,
                panel_totals=dict(public=diagonal, crossed=crossed))


if __name__ == "__main__":
    import torch
    from owner_choice import plain

    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
