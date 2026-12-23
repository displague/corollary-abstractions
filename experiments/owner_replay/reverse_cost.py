"""Paired comparison of two trusted local builds on opened numeric turns. See REVERSE.md."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
from itertools import chain
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

from experiments.owner_choice import learn, native, plain
from . import balanced_models, counted_panels, initial_facts, initial_facts_reference
from . import observer_model, observer_vote, padding_cost, scope_native, verbs, verbs_reference


def sentence(panel, tokens):
    ids, flags = learn.encode(tokens, panel.vocab, panel.arm)
    return native.Sentence.from_buffer_copy(bytes(ids) + bytes(chain.from_iterable(flags)))


def same_vote(panels, weights, data):
    # Votes has three trailing ABI padding bytes whose contents are unspecified.
    a, b = (panel.call(weights, data) for panel in panels.values())
    if a.status != b.status or bytes(a.choices) != bytes(b.choices):
        raise ValueError("Different native votes or status")
    return a.status


def rejection(panels, tokens):
    """Force a retry even though two safe voters agree. Leave the real fits untouched."""
    first = panels["before"]
    data = sentence(first, tokens)
    weights = observer_vote.Weights(*(first.weights[0] for _ in learn.SEEDS))
    if any(same_vote(panels, weights, data) for _ in range(2)):
        raise ValueError("Missing successful repeat before rejection")
    bad = native.Sentence.from_buffer_copy(data)
    bad[-1] = 1  # A flag on padding is invalid even after a hit.
    if not same_vote(panels, weights, bad):
        raise ValueError("Accepted invalid input")
    expected = first.reference(tokens)
    for value in (65., float("nan"), None):
        if value is None:
            # Force an exact tie in the third voter's first pointer column
            # without disturbing the reverse GRU or invalidating its weights.
            weights[2] = first.weights[0]
            pointer = len(weights[2]) - (4 * 48 + 4)
            weights[2][pointer:pointer+48] = [0.] * 48
        else:
            weights[2][-1] = value
        if not same_vote(panels, weights, data):
            raise ValueError("Accepted unsafe third fit")
        for panel in panels.values():
            forced = observer_vote.Fused(panel.reference, weights, panel.call,
                                         acts=panel.acts, reading=panel.reading)
            if forced(tokens) != expected or forced.calls != 1 or forced.fallbacks != 1:
                raise ValueError("Expected a whole-panel Python retry")
    return dict(invalid_input=1, invalid_third_fit=2, tied_third_fit=1, forced_retries_per_build=3)


def qualify(builds, models, lines, **options):
    voters = [models[key] for key in verbs.SINGLES]
    weights, scores = [], {}
    for key, model in zip(verbs.SINGLES, voters, strict=True):
        raw = b"".join(p.numpy().tobytes() for p in model.parameters())
        if len(raw) != c.sizeof(native.Weights):
            raise ValueError("Incorrect choice width")
        w = native.Weights.from_buffer_copy(raw)
        weights.append(w)
        # This helper compares the entire Scores struct including masks and
        # status, then checks its second build against the PyTorch reference.
        result = padding_cost.raw_comparison(dict(full=builds["before"], prefix=builds["after"]),
                                             model, w, lines)
        baseline = scope_native._Scope(model, w, builds["before"].one)
        if result["python"] != scope_native.compare(baseline, lines) or baseline.calls <= baseline.fallbacks:
            raise ValueError("Changed Python qualification or no successful native work")
        scores[key] = result
    reference = observer_model.Panel(voters, **options)
    joined = observer_vote.Weights(*weights)
    panels = {k: observer_vote.Fused(reference, joined, b.vote, **options) for k, b in builds.items()}
    a, b = (observer_vote.compare(panel, lines) for panel in panels.values())
    valid = [tokens for tokens in map(learn.tokenize, lines) if 0 < len(tokens) < learn.WIDTH]
    retries = sum(same_vote(panels, joined, sentence(reference, t)) != 0 for t in valid)
    if a != b or a != dict(calls=len(valid), retries=retries):
        raise ValueError("Changed retry counts or unaccounted native status")
    checks = rejection(panels, valid[0])
    return panels, dict(scores=scores, votes=a, rejection=checks)


def nonzero_padding(builds, panel):
    """Exercise changes to a reused buffer and revisit the first fit after eviction."""
    w = native.Weights.from_buffer_copy(panel.weights[0])
    w[0] = .375
    data = [sentence(panel, ["word"] * n) for n in range(1, learn.WIDTH)]

    def check(x):
        a, b = (build.one(w, x) for build in builds.values())
        if a.status or bytes(a) != bytes(b):
            raise ValueError("Changed scores after modifying the fit")

    for x in [*reversed(data), *data]:
        check(x)
    original = w[:]
    reverse = 158 * 16 + 72 * (18 + 24 + 2)
    for index in (0, reverse, reverse + 72 * 18, reverse + 72 * 42, reverse + 72 * 43, 1):
        w[index] += .25
        check(data[0])
        check(data[0])
    w[:] = original
    check(data[0])
    return dict(active_min=2, active_max=learn.WIDTH, length_checks=2*len(data),
                in_place_fits=7, revisited_after_eviction=True)


@torch.inference_mode()
def paired(panels, inputs, phase):
    elapsed = {k: [] for k in panels}
    for pair in panels.values():
        for p in pair:
            p.calls = p.fallbacks = 0
    for i, tokens in enumerate(inputs):
        answers = []
        for k in tuple(panels)[::1 if (phase+i) % 2 == 0 else -1]:
            judgment, item = panels[k]
            start = perf_counter_ns()
            answer = judgment(tokens), item(tokens)
            end = perf_counter_ns()
            elapsed[k].append(end-start)
            answers.append((answer, judgment.fallbacks, item.fallbacks))
        if answers[0] != answers[1]:
            raise ValueError("Changed timed decision or retry")
    result = {}
    for k, (judgment, item) in panels.items():
        if any(p.calls != len(inputs) or p.calls <= p.fallbacks for p in (judgment, item)):
            raise ValueError("Missing timed native work")
        result[k] = dict(**padding_cost.timing(elapsed[k]), calls=judgment.calls+item.calls,
                         judgment_retries=judgment.fallbacks, item_retries=item.fallbacks)
    before, after = (median(elapsed[k][1:]) for k in ("before", "after"))
    return dict(**result, reduction=round(1-after/before, 5), improved=after < before,
                target=10*after <= 9*before)


def run(before, after):
    builds = dict(before=padding_cost.Build(before), after=padding_cost.Build(after))
    if builds["before"].digest == builds["after"].digest or torch.get_num_threads() != 1:
        raise ValueError("Expected distinct builds and a single CPU thread")
    sources = dict(verbs=verbs_reference, initial_facts=initial_facts_reference)
    turns = [s for source in sources.values() for prompt in source.schedule() for s in prompt[:3]]
    inputs = [learn.tokenize(s) for s in turns]
    if any(not 0 < len(t) < learn.WIDTH or not any(w.isdecimal() for w in t) for t in inputs):
        raise ValueError("Expected only opened numeric turns")
    lines = sorted(set(turns)) + scope_native.probes()
    if not set(range(1, learn.WIDTH)) <= set(map(len, map(learn.tokenize, lines))):
        raise ValueError("Missing active lengths")
    judgment, joint = qualify(builds, initial_facts.load("joint"), lines,
                              acts=verbs.fit.ACTS, reading=verbs.Frame)
    item, project = qualify(builds, balanced_models.load("project"), lines,
                            acts=counted_panels.fit.ACTS, reading=counted_panels.Roles)
    extra = nonzero_padding(builds, judgment["before"])
    panels = {k: (judgment[k], item[k]) for k in builds}
    rounds = []
    for phase in range(3):
        # Qualification populated the main thread's cache. Each worker starts
        # cold, so first_ms records the first pair separately from warm times.
        with ThreadPoolExecutor(max_workers=1) as worker:
            rounds.append(worker.submit(paired, panels, inputs, phase).result())
    return dict(binaries={k: b.digest for k, b in builds.items()},
                bytes=dict(before=before.stat().st_size, after=after.stat().st_size),
                inputs={k: source.INPUTS for k, source in sources.items()},
                turns=len(turns), unique=len(set(turns)), parity=dict(joint=joint, project=project),
                nonzero_padding=extra, prepared=rounds, prediction=all(r["target"] for r in rounds),
                faster=all(r["improved"] for r in rounds), python=sys.version.split()[0],
                torch=str(torch.__version__), threads=torch.get_num_threads())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(args.before, args.after), indent=2, sort_keys=True))
