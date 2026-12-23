"""ADR 0093. Offline, single-turn proposal comparisons. No local approval writes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
from random import Random
from statistics import median
from time import perf_counter_ns

import torch

from owned import Participants, Request, request
from participant_native import Native, TOLERANCE, decision, receipt
import participant_reader as reader


def load():
    root = reader.ROOT
    report = json.loads((root/"participant_history.json").read_bytes())
    domains = reader.lexicon.load()
    models = []
    for seed in reader.SEEDS:
        file = reader.path(root, "external", seed)
        if sha256(file.read_bytes()).hexdigest() != report["hashes"][file.relative_to(root).as_posix()]:
            raise ValueError("Changed participant checkpoint")
        models.append(reader.load(root, "external", seed, domains, report["training"]["external"]["digest"]))
    return models


class Cached:
    """Reuse the initial backward state after consuming a suffix of padding."""
    @torch.inference_mode()
    def __init__(self, models, *, unseeded=False):
        self.models = tuple(models)
        self.calls = self.fallbacks = 0
        self.states = []
        for m in self.models:
            if (m.training or m.vocab != models[0].vocab or m.domains is not models[0].domains
                    or m.words.weight[0].any()):
                raise ValueError("Require shared features and zero padding")
            states = torch.zeros((reader.LIMIT+1, 2, 1, 32))
            if not unseeded:
                outputs, _ = m.context(torch.zeros(1, reader.LIMIT, 40))
                states[:-1, 1, 0] = outputs[0, :, 32:]
            self.states.append(states)

    @torch.inference_mode()
    def votes(self, turn):
        self.calls += 1
        first = self.models[0]
        n = len(turn.tokens)
        x = torch.tensor([reader.encode(turn, first.vocab, first.domains)[:n]])
        ids, extra = x[:, :, 0], x[:, :, 1:].float()
        votes = []
        for m, state in zip(self.models, self.states, strict=True):
            h, _ = m.context(torch.cat((m.words(ids), extra), -1), state[n])
            gate, scores = m.gate(h.amax(1)), m.addresses(h)
            if not torch.isfinite(gate).all() or not torch.isfinite(scores).all() or gate.item() <= 0:
                votes.append(None)
            else:
                votes.append(Participants(*scores[0].argmax(0).tolist()))
        return votes


def synthetic():
    rng = Random(93)
    for n in range(1, reader.LIMIT+1):
        p = rng.randrange(n)
        words = tuple("8" if i == p else rng.choice(("said", "heard", "Eva", "nork", "box", "was"))
                      for i in range(n))
        yield "synthetic", Request(words, ((p, 8),), tuple(bool(rng.randrange(2)) for _ in words))


def opened():
    from direction_checks import matched
    from participant_checks import reversals
    from qualifier_checks import family

    pins = {
        "direction": "de34f1d4c5bd73346cf87203fa163b2b7764e5a1b500bbc0c078b68101394a59",
        "participant": "a1d131bc8faf2e9d728afac64f4a0edef19380ebbf42d0c9f6d8c249178dbb23",
        "alignment": "a27ad85464117a48e230c5206881290d9e45a298c98824434dc5e73ee3984f7f",
        "linked": "a80c54256a915f4ad466425841d5f8e7f03e6c0d1d597f8671c1858ff5536747",
    }
    for name, digest in pins.items():
        text = (reader.ROOT/f"{name}_cases.json").read_text(encoding="utf8")
        if sha256(text.encode()).hexdigest() != digest:
            raise ValueError(f"Changed {name} inputs")
        for key, cases in json.loads(text).items():
            after = key in ("b", "d")
            for case in cases:
                if name == "linked":
                    (facts, _), targets, _, _ = family(case, keep_unreadable=True)
                    claims = (*facts, *targets.values())
                else:
                    if name == "direction":
                        case = dict(matched(case, after), sender_verb="said", listener_verb="heard")
                    claims = [c for pair in reversals(case, after) for c in pair]
                for claim in claims:
                    turn = request(claim.text)
                    if turn and len(turn.quantities) == 1:
                        yield name, turn


def panel(models, engine):
    p = reader.Panel(models, wordnet=True)
    p.native = engine
    return p


@torch.inference_mode()
def compare(engine, samples, *, cached=None):
    models = engine.models
    reference, selected = panel(models, None), panel(models, engine)
    negative = Cached(models, unseeded=True) if cached else None
    groups = {}
    start, retries = engine.calls, engine.fallbacks
    for name, turn in samples:
        row = groups.setdefault(name, dict(inputs=0, active_gates=0, max_error=0.,
                                          raw_mismatches=0, retries=0, effective_mismatches=0,
                                          panel_mismatches=0))
        row["inputs"] += 1
        x = torch.tensor([reader.encode(turn, models[0].vocab, models[0].domains)])
        expected = [m.classify(turn) for m in models]
        row["active_gates"] += sum(v is not None for v in expected)
        native = engine.logits(turn)
        for m, raw, target in zip(models, native, expected, strict=True):
            gate, addresses = m(x)
            baseline = torch.cat((gate, addresses.flatten()))
            err = (baseline - torch.tensor(raw)).abs().max().item()
            if not math.isfinite(err) or err > TOLERANCE:
                raise ValueError(f"Excessive drift on {name} input {row['inputs']}")
            row["max_error"] = max(row["max_error"], err)
            row["raw_mismatches"] += decision(raw) != target
        before = engine.fallbacks
        row["effective_mismatches"] += sum(a != b for a, b in zip(
            expected, engine.votes(turn), strict=True))
        row["retries"] += engine.fallbacks - before
        row["panel_mismatches"] += selected.classify(turn) != reference.classify(turn)
        if row["effective_mismatches"] or row["panel_mismatches"]:
            raise ValueError("Changed panel decision")
        if cached:
            misses = sum(a != b for a, b in zip(expected, cached.votes(turn), strict=True))
            row["cached_mismatches"] = row.get("cached_mismatches", 0) + misses
            if misses:
                raise ValueError("Changed cached decision")
            changed = sum(a != b for a, b in zip(expected, negative.votes(turn), strict=True))
            row["unseeded_mismatches"] = row.get("unseeded_mismatches", 0) + changed
    n = sum(row["inputs"] for row in groups.values())
    if (not 0 < sum(row["active_gates"] for row in groups.values()) < 3*n
            or engine.calls - start != 2*n or engine.fallbacks - retries >= 2*n
            or engine.fallbacks - retries != 2*sum(row["retries"] for row in groups.values())):
        raise ValueError("Native path unverified or inconsistent fallback")
    return groups


@torch.inference_mode()
def benchmark():
    provenance = json.loads(receipt())
    del provenance["checkout"]
    begin = perf_counter_ns()
    models = load()
    loaded = perf_counter_ns()
    cached = Cached(models)
    seeded = perf_counter_ns()
    native = Native(models)
    bound = perf_counter_ns()
    samples = list(opened())
    if Counter(name for name, _ in samples) != dict(direction=96, participant=96, alignment=96, linked=239):
        raise ValueError("Changed eligible input counts")
    checks = compare(native, samples, cached=cached)
    panels = {k: panel(models, backend) for k, backend in
              (("full", None), ("cached", cached), ("rust", native))}
    names = list(panels)
    times = {name: [] for name in names}
    expected = [panels["full"].classify(turn) for _, turn in samples]  # warm reference
    calls, retries = native.calls, native.fallbacks
    for round_id in (-1, 0, 1, 2):
        order = names[1:] if round_id < 0 else names[round_id:] + names[:round_id]
        for mode in order:
            for (_, turn), target in zip(samples, expected, strict=True):
                t = perf_counter_ns()
                proposal = panels[mode].classify(turn)
                ns = perf_counter_ns()-t
                if proposal != target:
                    raise ValueError(f"Different {mode} panel decision")
                if round_id >= 0:
                    times[mode].append(ns / 1e6)
        if round_id < 0:
            calls, retries = native.calls, native.fallbacks
    if native.calls-calls != 3*len(samples):
        raise ValueError("Missing native calls")
    timing = {k: dict(n=len(v), median=median(v), p95=sorted(v)[math.ceil(.95*len(v))-1])
              for k, v in times.items()}
    return dict(checks=checks, python=platform.python_version(), torch=torch.__version__,
                threads=torch.get_num_threads(), provenance=provenance,
                native_calls=native.calls-calls,
                retries=native.fallbacks-retries, ms=timing, setup_ms=dict(
                    load=(loaded-begin)/1e6, cached=(seeded-loaded)/1e6, rust=(bound-seeded)/1e6))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write to a fresh destination")
    args = parser.parse_args()
    torch.set_num_threads(1)
    result = json.dumps(benchmark(), indent=2, sort_keys=True)
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(result+"\n")
    print(result)
