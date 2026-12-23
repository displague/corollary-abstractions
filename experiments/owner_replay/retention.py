"""Opened pilot and fresh populations. Post hoc diagnostics only."""
import json

from experiments.owner_choice import audit, plain, report, trial
from experiments.owner_choice.episodes import cases
from . import benchmark


def run():
    import torch
    torch.set_num_threads(1)
    result = {}
    for seed in benchmark.SEEDS:
        arm = f"joint-{seed}"
        benchmark.check(arm)
        infer, _, model = benchmark.load(arm, True)
        populations = {}
        for population in audit.PINS:
            rows, trace = trial.score(cases(population), audit.expected(population), infer, False)
            summary = report.summarize(rows, trace, 20, False)
            populations[population] = {k: summary[k] for k in (
                "actions", "proofs", "total", "probes", "same_nonempty", "original_time", "wins")}
        result[arm] = dict(populations=populations, calls=model.calls, retries=model.fallbacks)
    return result


if __name__ == "__main__":
    with plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
