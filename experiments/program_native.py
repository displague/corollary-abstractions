"""Validate the linked Rust scorer inside the unchanged ordered request trial."""
from collections import defaultdict
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import expression_engine
import program_cases
import program_pool as pool
import program_replay as ref
import role_native
from program_replay import replay


def competitions(values):
    """The two callers vote on the full list or on one pair. Include MISSING in both."""
    plans = pool.legal(values)
    yield plans
    if len(values) > 2:
        pairs = defaultdict(dict)
        for index, plan in plans.items():
            pairs[tuple(sorted((plan.left, plan.right)))][index] = plan
        yield from pairs.values()


def winners(scores, plans):
    probabilities = pool.vote(scores, plans)
    high = max(probabilities.values())
    return {key for key, value in probabilities.items() if value == high}


def close(scores, values):
    # Each softmax coordinate changes by at most half the L-infinity
    # logit error in real arithmetic. Leave additional rounding room.
    for plans in competitions(values):
        a, b = sorted(pool.vote(scores, plans).values(), reverse=True)[:2]
        if a-b <= 4*role_native.TOLERANCE:
            return True
    return False


class Guarded(role_native.kernel._Kernel):
    """Only used for the two known top-one callers. No quorum or signed mode."""
    def __init__(self, panel, library):
        if panel.mode != "words" or panel.quorum:
            raise ValueError("Unsupported decision contract")
        super().__init__(panel.encoder)
        self.native = role_native.qualify(panel, library)
        self.retries = 0
        self.audit = True
        self.errors = torch.zeros(3)
        self.votes = self.changed = self.checked = 0

    def _scores(self, sample, tensors):
        scores = self.native(sample, tensors)
        values = sample[0].values
        retry = close(scores, values)
        if self.audit or retry:
            expected = self.native.reference(sample, tensors)
            if self.audit:
                self.checked += 1
                self.errors = torch.maximum(self.errors, role_native._compare(scores, expected))
                for plans in competitions(values):
                    self.votes += 1
                    if winners(scores, plans) != winners(expected, plans):
                        self.changed += 1
                        if not retry:
                            raise ValueError("Unguarded vote change")
            if retry:
                self.retries += 1
                return expected
        return scores


def install(policy, guarded):
    full = policy.original
    strategy = replace(full.base, arithmetic=guarded)
    return replace(policy, original=replace(full, original=replace(full.original, base=strategy)))


def measure(chat, groups, items):
    start = perf_counter_ns()
    runs = ref.histories(chat, groups)
    split = perf_counter_ns()
    single, tasks, answers = replay.standalone(chat, None, items)
    end = perf_counter_ns()
    rows = [r for group in runs.values() for r in group]
    clocks = dict(wall_ms=(end-start)/1e6, histories_wall_ms=(split-start)/1e6,
                  histories_ms=sum(r["ns"] for r in rows)/1e6,
                  standalone_ms=sum(r.ms for r in answers),
                  split_ms=sum(r["ns"] for r in runs["public"])/1e6,
                  writers_ms=sum(r["ns"] for k, v in runs.items() if k != "public" for r in v)/1e6,
                  combined_ms=sum(r["ns"] for r in rows)/1e6+sum(r.ms for r in answers))
    expected = ref._ordered("asking_learned.json", ref.LEARNED)
    if single["candidate"]["outputs_sha256"] != expected["single"]["candidate"]["outputs_sha256"]:
        raise ValueError("Standalone answers changed")
    evidence = {k: {f: v[f] for f in ("correct", "wrong", "unscored", "outputs_sha256")}
                for k, v in tasks.items()}
    return dict(histories=ref.verify(groups, runs), standalone=evidence), clocks


def run():
    groups = program_cases.groups()
    items = {k: replay.public.public.cases(k) for k in replay.public.public.PINS}
    start = perf_counter_ns()
    original = ref.policy()
    built = perf_counter_ns()
    library = expression_engine.BINARY
    panel = Guarded(original.original.base.arithmetic, library)
    variant = install(original, panel)
    ready = perf_counter_ns()
    sessions = {"torch": ref.instance(original), "rust": ref.instance(variant)}
    known, _ = measure(sessions["torch"], groups, items)
    compared, _ = measure(sessions["rust"], groups, items)
    scripts = [replay.ROLE._scripts(replay.chat.factory, p, replay.SUITE) for p in (original, variant)]
    expected = ref._ordered("asking_learned.json", ref.LEARNED)["scripts"]["scores"]
    if compared != known or scripts[0] != scripts[1] or scripts[0][0] != expected:
        raise ValueError("Warm comparison changed answers")
    native = panel.native
    if not 0 < panel.checked == native.calls or native.fallbacks:
        raise ValueError("Missing native checks or unexpected retries")
    panel.audit = False
    warm = dict(evaluated=panel.checked, errors=panel.errors.tolist(), retries=panel.retries,
                votes=panel.votes, changed_before_guard=panel.changed,
                qualification=native.qualification_errors, script_scores=scripts[0][0],
                scripts_sha256=replay.ROLE._digest(scripts[0][1]))
    rounds = []
    for phase in range(4):
        before, guarded = native.calls, panel.retries
        order = list(sessions)[::1 if phase in (0, 3) else -1]
        results = {}
        for name in order:
            evidence, clocks = measure(sessions[name], groups, items)
            if evidence != known:
                raise ValueError("Changed timed replies, decisions or paths")
            results[name] = clocks
        rounds.append(dict(order=order, **results, calls=native.calls-before, retries=panel.retries-guarded))
        print(phase+1, file=sys.stderr, flush=True)
    if (native.fallbacks or len({r["calls"] for r in rounds}) != 1
            or not all(0 <= r["retries"] < r["calls"] for r in rounds)):
        raise ValueError("Unexpected fallback or missing work")
    times = {name: {k: median(r[name][k] for r in rounds) for k in rounds[0][name]} for name in sessions}
    return dict(seeds=pool.arithmetic.roles.SEEDS, torch=str(torch.__version__), python=sys.version.split()[0],
                library_sha256=sha256(library.read_bytes()).hexdigest(),
                threads=torch.get_num_threads(), setup_ms=(built-start)/1e6,
                extra_ms=(ready-built)/1e6, snapshot_bytes=role_native.c.sizeof(role_native.Panel),
                warm=warm, evidence=known, rounds=rounds, medians=times,
                calls=native.calls, fallbacks=native.fallbacks)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), replay.trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
