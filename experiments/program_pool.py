"""Opened source-local proposal audit. No key, task or route is an input to propose()."""
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_replay as replay
import binding_reader as reader
from binding_reader import arithmetic, fit, wide
from operation_program import Op, Program, Python
from quantity_literals import NUM


@dataclass
class Menu:
    source: int
    values: tuple
    ranked: dict
    hidden: dict
    chosen: bool
    allowed: bool | None
    pair: tuple | None
    conditional: Program | None
    body_only: dict | None = None


def hide(sample):
    """Remove question words and their spelling links. Keep segmentation and literals."""
    text, start = sample
    words = tuple(w if i < start or w == NUM else f"<hide-{i}>" for i, w in enumerate(text.words))
    return replace(text, words=words), start


def legal(values):
    return {index: p for index, p in arithmetic._programs(len(values))
            if (v := p.execute(values, Python)) is not None and v >= 0}


def vote(raw, plans):
    """Restrict before softmax. None competes as an explicit missing argument."""
    logits = raw[:, [*plans, arithmetic.roles.MISSING]]
    if logits.shape[0] != 3 or not logits.isfinite().all():
        raise ValueError("Invalid linked scores")
    return dict(zip([*plans.values(), None], logits.softmax(1).mean(0).tolist(), strict=True))


def winner(scores):
    high = max(scores.values())
    choices = [key for key, value in scores.items() if value == high]
    return choices[0] if len(choices) == 1 else None


def ranks(scores, plan):
    return (1+sum(v > scores[plan] for v in scores.values()),
            sum(v >= scores[plan] for v in scores.values()))


def menu(panel, sample, source, values, times, *, chosen=False, allowed=None, pair=None, body=None):
    start = perf_counter_ns()
    plans = legal(values)
    parsed = perf_counter_ns()

    def forward(x):
        return panel._scores(x, panel.encoder.tensors(x))

    raw = forward(sample)
    only = {k: p for k, p in plans.items() if tuple(sorted((p.left, p.right))) == pair}
    proposal = winner(vote(raw, only)) if only else None
    ranked = vote(raw, plans)
    scored = perf_counter_ns()
    hidden = vote(forward(hide(sample)), plans)
    alone = vote(forward(body), plans) if body else None
    times["execute_ms"] += (parsed-start)/1e6
    times["rank_ms"] += (scored-parsed)/1e6
    times["controls_ms"] += (perf_counter_ns()-scored)/1e6
    return Menu(source, values, ranked, hidden, chosen, allowed, pair, proposal, alone)


def propose(full, lines):
    """Trace candidate sources, even those never reached after earlier decisions."""
    panel = full.base.arithmetic
    if panel.mode != "words" or panel.quorum:
        raise ValueError("Expected the nonnegative Words panel")
    start = perf_counter_ns()
    current = len(lines)-1
    raw = lines[-1]
    query = fit.base.tokens(raw)
    history = lines[:-1][-4:]
    options = list(wide.candidates(history, raw, wide.SLOTS))
    selected = reader.chat.choose(options, query)[0] if options else None
    stats = Counter(prior_considered=len(history), prior_eligible=len(options),
                    prior_outside_history=current-len(history))
    menus = {}
    stats["retrieval_ms"] += (perf_counter_ns()-start)/1e6
    for distance, source, words, values in options:
        index = current-distance
        chosen = distance == selected
        start = perf_counter_ns()
        allowed = full.permit(words, query)
        stats["gate_ms"] += (perf_counter_ns()-start)/1e6
        stats["gate_width"] += len(words)+len(query)+1 > replay.trial.reader.fit.reader.WIDTH
        stats["gate_admitted"] += allowed
        body = wide.parse(source)
        sample = wide.prepare(source+" "+raw)
        if not body or not sample or len(body.words) >= len(sample[0].words):
            stats["prior_unreadable"] += 1
            continue
        text, _ = sample
        if text.words[:len(body.words)] != body.words or text.values[:len(values)] != values:
            raise ValueError("Changed addresses")
        stats["question_literals"] += len(text.values) > len(values)
        start = perf_counter_ns()
        rows = fit.proposals(words, query, full.vocab, full.original.forms, full.arm)
        position, _ = reader.choose(full, rows)
        pair = list(combinations(range(len(values)), 2))[position] if position is not None else None
        stats["pair_ms"] += (perf_counter_ns()-start)/1e6
        menus[index] = menu(panel, (text, len(body.words)), index, values, stats,
                            chosen=chosen, allowed=allowed, pair=pair, body=wide.prepare(source))
    sample = wide.prepare(raw)
    if sample:
        stats["current_eligible"] += 1
        stats["current_no_boundary"] += sample[1] == 0
        menus[current] = menu(panel, sample, current, sample[0].values, stats)
    return menus, stats


def check_step(lines, row, menus):
    """Compare reconstructed probes against actual retrieval, evidence and calculation."""
    step = row["decisions"][-1]
    trace = row["traces"][-1]
    if step:
        m = menus.get(len(lines)-1-step["distance"])
        if m is None:
            if step["stage"] == "program":
                raise ValueError("Program on unreadable source")
            return
        if not m.chosen or m.allowed != step["allowed"]:
            raise ValueError("Retrieval or admission mismatch")
        if m.allowed:
            if step.get("pair") != m.pair:
                raise ValueError("Pair mismatch")
            p = m.conditional
            if step.get("choice") != ((int(p.op), p.left, p.right) if p else None):
                raise ValueError("Conditional operation mismatch")
    if trace and "distance" in trace:
        m = menus[len(lines)-1-trace["distance"]]
        if (not step or not m.chosen or not m.allowed or m.conditional is None
                or m.conditional != Program(Op[trace["op"].upper()], *trace["slots"])
                or m.conditional.execute(m.values, Python) != trace["total"]):
            raise ValueError("Memory execution mismatch")


def plan_id(p):
    return None if p is None else (int(p.op), p.left, p.right)


def signature(menus):
    # No source text. Preserve local addresses, legal results and tie intervals.
    return [[m.source, m.chosen, m.allowed, m.pair, plan_id(m.conditional),
             [[plan_id(p), p.execute(m.values, Python) if p else None,
               ranks(m.ranked, p), ranks(m.hidden, p),
               ranks(m.body_only, p) if m.body_only else None] for p in m.ranked]]
            for m in menus.values()]


def observed(lines, row, key):
    """The strict public extractor and an independent proof of the exact operation."""
    v = replay.public.public.extract(row["replies"][-1])
    value = v if isinstance(v, Fraction) else None
    path = row["paths"][-1]
    trace = row["traces"][-1]
    route = replay.path(path, trace)
    exact = False
    if trace:
        source = len(lines)-1-trace.get("distance", int(trace["prior"]))
        if not 0 <= source < len(lines) or trace["source"] != lines[source] or trace["total"] != value:
            raise ValueError("Invalid source or answer")
        if trace["kind"] == "program":
            exact = (key["source"] == source and trace["op"] == key["op"]
                     and list(trace["slots"]) == key["slots"])
            if exact and key["value"] != value:
                raise ValueError("Wrong result on an exact program")
    return value, route, exact


def missed(lines, row, m, gold, route):
    if m is None or gold not in m.ranked:
        return "not available"
    if row["paths"][-1].get("ask") is False:
        return "request denied"
    if route in ("active_word", "new_word", "earlier_tool"):
        return route
    if m.source == len(lines)-1:
        if route != "standalone":
            return "current preempted" if route == "memory" else "current no program"
        trace = row["traces"][-1]
        if trace["kind"] != "program":
            return "current count"
        if sorted(trace["slots"]) != sorted((gold.left, gold.right)):
            return "current pair"
        return "current direction" if trace["op"] == gold.op.name.lower() else "current operation"
    if not row["decisions"][-1]:
        return "no memory decision"
    if not m.chosen:
        return "other source"
    if not m.allowed:
        return "evidence denied"
    if m.pair != tuple(sorted((gold.left, gold.right))):
        return "pair"
    if m.conditional != gold:
        return "operation" if m.conditional else "no operation"
    raise ValueError("Unexplained loss after a correct proposal")


def score(stats, lines, row, key, menus):
    value, route, exact = observed(lines, row, key)
    target = key["value"]
    actual = value is not None
    intent = key["intent"]
    s = stats.setdefault(intent, Counter())
    s["total"] += 1
    s["actual"] += actual
    s["actual_exact"] += exact
    s["legal"] += bool(menus)
    s["menus"] += len(menus)
    s["programs"] += sum(len(m.ranked)-1 for m in menus.values())
    proposed = [(m, winner(m.ranked)) for m in menus.values() if winner(m.ranked)]
    s["any_top"] += bool(proposed)
    s["any_top_new"] += bool(proposed) and not actual
    s["forced_new"] += bool(menus) and not actual
    if target is None:
        return
    if intent == "unbound":
        s[key["reason"]] += 1
    correct = actual and value == target
    s["actual_right"] += correct
    s["actual_wrong"] += actual and not correct
    s["right_no_proof"] += correct and not exact
    hits = sum(p.execute(m.values, Python) == target for m in menus.values() for p in m.ranked if p)
    s["legal_numeric"] += hits > 0
    s["collisions"] += hits > 1
    numeric = any(p.execute(m.values, Python) == target for m, p in proposed)
    s["any_top_numeric"] += numeric
    if intent == "unbound":
        return
    m = menus.get(key["source"])
    gold = Program(Op[key["op"].upper()], *key["slots"])
    prior = key["source"] < len(lines)-1
    group = "prior" if prior else "current"
    stage = "exact" if exact else missed(lines, row, m, gold, route)
    stats.setdefault("outcome", Counter())[stage] += 1
    r = stats.setdefault(group, Counter())
    r["total"] += 1
    r["exact"] += exact
    if m is None or gold not in m.ranked:
        return
    if gold.execute(m.values, Python) != target:
        raise ValueError("Proposal changed operand identity")
    s["executable"] += 1
    s["miss_with_solution"] += not correct
    s["wrong_with_solution"] += actual and not correct
    s["top_wrong_derivation"] += numeric and winner(m.ranked) != gold
    s["top_wrong_derivation_only"] += numeric and winner(m.ranked) != gold and len(menus) == 1
    s["traced_wrong_derivation"] += correct and not exact and (row["traces"][-1] or {}).get("kind") == "program"
    r["executable"] += 1
    r["first_add"] += gold == Program(Op.ADD, 0, 1)
    r["miss_top"] += not correct and winner(m.ranked) == gold
    r["miss_top3"] += not correct and ranks(m.ranked, gold)[1] <= 3
    for k in (1, 3, 5):
        r[f"random{k}"] += min(k, len(m.ranked))/len(m.ranked)
        for name, scores in (("top", m.ranked), ("hidden", m.hidden)):
            best, worst = ranks(scores, gold)
            r[f"{name}{k}"] += worst <= k
            r[f"{name}{k}_tie"] += best <= k < worst
    if prior:
        r["body_comparable"] += m.body_only is not None
        if m.body_only:
            r["body_only"] += winner(m.body_only) == gold
            r["with_question"] += winner(m.ranked) == gold
        r["selected"] += m.chosen
        r["allowed"] += m.allowed
        r["selected_allowed"] += m.chosen and m.allowed
        r["pair"] += m.pair == tuple(sorted(key["slots"]))
        r["conditional"] += m.conditional == gold
        r["both"] += m.conditional == gold and winner(m.ranked) == gold
        r["conditional_selected"] += m.conditional == gold and m.chosen
        r["conditional_admitted"] += m.conditional == gold and m.chosen and m.allowed


def run():
    import program_cases
    import program_replay

    groups = program_cases.groups()
    policy = program_replay.policy()
    instance = program_replay.instance(policy)
    runs = program_replay.histories(instance, groups)
    observed = program_replay.verify(groups, runs)
    results = {}
    for name, histories, keys in groups:
        rows = runs[name]
        stats, digest = dict(sources=Counter()), sha256()
        elapsed = 0
        for lines, row, key in zip(histories, rows, keys, strict=True):
            start = perf_counter_ns()
            menus, eligibility = propose(policy.original, lines)
            elapsed += perf_counter_ns()-start
            check_step(lines, row, menus)
            stats["sources"].update(eligibility)
            digest.update(json.dumps(signature(menus)).encode()+b"\n")
            score(stats, lines, row, key, menus)
        results[name] = dict(**stats, programs_sha256=digest.hexdigest(),
                             proposals_ms=elapsed/1e6, sessions_ms=sum(row["ns"] for row in rows)/1e6)
    return dict(groups=results, observed=observed, seeds=arithmetic.roles.SEEDS,
                threads=torch.get_num_threads(), python=sys.version.split()[0], torch=str(torch.__version__))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), replay.trial.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
