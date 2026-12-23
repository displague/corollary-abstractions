"""Hold the memory gate fixed. Decide which source mentions can compete."""
from dataclasses import dataclass, replace
from itertools import combinations
from time import perf_counter_ns

import torch

import binding_fit as fit
import binding_native as native
import paired_arithmetic as arithmetic
import turn_reader as earlier
import turn_width as wide
from operation_program import Program, Python
from turn_reader import ROOT, chat, trial


PIN = "b47922a899baea2df1ffb5bc099bc3b249f2daf21751de40b15465682926df95"
SINGLES = tuple(f"full-{seed}" for seed in fit.SEEDS)


def load(directory=ROOT/"binding-fits"):
    return earlier.load_panels(directory, ROOT/"binding_fit.json", PIN, fit)


@dataclass(frozen=True)
class Policy(chat.Policy):
    arm: str = ""
    vocab: object = None
    infer: object = None
    reference: object = None
    close: list | None = None
    single: int | None = None


def rank(scores, single=None):
    """The positive-minus-negative logit ranks one pair within one session."""
    x = torch.tensor(scores, dtype=torch.float64, device="cpu")
    if (x.ndim != 3 or x.shape[1:] != (3, 8) or not 1 <= x.shape[0] <= native.LIMIT
            or not x.isfinite().all()):
        raise ValueError("Invalid proposal scores")
    margins = x[:, :, 1]-x[:, :, 0]
    if single is not None:
        if type(single) is not int or not 0 <= single < 3:
            raise ValueError("Bad voter")
        totals = margins[:, single]
    else:
        totals = margins.mean(1)
    if len(totals) == 1:
        return 0, False
    values, indices = totals.topk(2)
    gap = (values[0]-values[1]).item()
    # Two logits per candidate and two competing candidates.
    return (indices[0].item() if gap else None), gap <= 4*native.single.TOLERANCE


def choose(policy, rows):
    scores = policy.infer(rows)
    position, close = rank(scores, policy.single)
    if close and policy.reference is not None:
        policy.close[0] += 1
        scores = policy.reference(rows)
        position, _ = rank(scores, policy.single)
    return position, scores


def conditional(panel, sample, pair):
    """Use the same frozen scores, legal outputs, missing vote and ties."""
    text, _ = sample
    scores = panel._scores(sample, panel.encoder.tensors(sample))
    plans = {index: plan for index, plan in arithmetic._programs(len(text.values))
             if tuple(sorted((plan.left, plan.right))) == pair
             and (v := plan.execute(text.values, Python)) is not None and v >= 0}
    indices = [*plans, arithmetic.roles.MISSING]
    logits = scores[:, indices]
    if not logits.isfinite().all():
        return None, "invalid scores"
    means = logits.softmax(1).mean(0)
    best, = torch.where(means == means.max())
    if len(best) != 1:
        return None, "operation tie"
    selected = plans.get(indices[best.item()])
    return selected, "selected" if selected else "missing"


def learned(scores, pair):
    """Secondary calculation control. Use the original nonnegative executor."""
    plan = earlier.decision(scores)[1]
    if plan is None:
        return None, "operation tie"
    p = fit.base.PROGRAMS[plan]
    return Program(p.op, pair[p.left], pair[p.right]), "selected"


class Attempt(wide.Attempt):
    def memory_plan(self, source, raw, words, query, values):
        policy = self.condition
        step = self.decision
        pairs = list(combinations(range(len(values)), 2))
        if policy.name in ("first", "last"):
            pair = pairs[0 if policy.name == "first" else -1]
        else:
            rows = fit.proposals(words, query, policy.vocab, policy.original.forms, policy.arm)
            if len(rows) != len(pairs):
                raise ValueError("Unaligned addresses")
            step["pairs"] = len(rows)
            position, scores = choose(policy, rows)
            if position is None:
                step["outcome"] = "pair tie"
                return None
            pair = pairs[position]
        step["pair"] = pair
        body = wide.parse(source)
        sample = wide.prepare(source+" "+raw)
        if not body or not sample or len(body.words) >= len(sample[0].words):
            step["outcome"] = "unreadable"
            return None
        text, _ = sample
        if text.words[:len(body.words)] != body.words or text.values[:len(values)] != values:
            raise ValueError("Changed literal addresses")
        if policy.name == "joint":
            plan, outcome = learned(scores[position], pair)
        else:
            plan, outcome = conditional(self.policy.arithmetic, (text, len(body.words)), pair)
        step["outcome"] = outcome
        if plan is not None:
            step["choice"] = (int(plan.op), plan.left, plan.right)
        return plan


class Trial(chat.Trial):
    def __init__(self, policy):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy, "turn"))


def factory(candidate=None):
    if isinstance(candidate, Policy):
        if candidate.name == "wide":
            return wide.Trial(candidate, "turn")
        return Trial(candidate)
    return earlier.factory(candidate)


def compose():
    models, setup = trial.previous.methods()
    original, times = trial.reader.compose(models)
    ordered = original["ordered"]
    start = perf_counter_ns()
    vocab, panels = load()
    loaded = perf_counter_ns()
    dll = chat.study.chat.typed.expression_engine.BINARY
    methods = {k: Policy(k, ordered.original, ordered.permit) for k in ("wide", "first", "last")}
    methods["frozen"] = original["frozen"]
    for arm, models in panels.items():
        methods[arm] = Policy(arm, ordered.original, ordered.permit, arm=arm, vocab=vocab,
                              infer=native.qualify(models, dll), reference=native.typed(models), close=[0])
    full = methods["full"]
    methods["typed"] = replace(full, name="typed", infer=full.reference, reference=None, close=None)
    methods["joint"] = replace(full, name="joint")
    methods.update({name: replace(full, name=name, single=i) for i, name in enumerate(SINGLES)})
    return methods, dict(**setup, **times, fits_ms=(loaded-start)/1e6,
                         panels_ms=(perf_counter_ns()-loaded)/1e6)
