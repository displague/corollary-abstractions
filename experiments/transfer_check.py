"""Recheck saved noisy-report checkpoints and summarize costs and paired outcomes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import torch

import transfer_trial as trial
from transfer_views import BUDGETS, RELIABILITY, controls, dataset, expected_accuracy, likelihood


def check(folder, report, seeds=trial.SEEDS):
    """Treat the tracked counts and recipe as the reference, never the checkpoint."""
    code = {name: sha256((trial.HERE / name).read_text(encoding="utf-8").encode()).hexdigest()
            for name in trial.SOURCE_FILES}
    if (code != report["code"] or report["spec"] != trial.SPEC
            or list(BUDGETS) != report["budgets"] or report["per_family"] != 96):
        raise ValueError("reference schema or training recipe changed")
    paths = set()
    for seed in seeds:
        ref = report["seeds"][str(seed)]
        views, y, _, _, families, digest = dataset(seed)
        if ref["data"] != digest:
            raise ValueError("dataset changed")
        test = slice(-len(families), None)
        for src, dst in (("text", "sensor"), ("sensor", "text")):
            scores = controls(dst, views["gold"][dst][test], y[test], families)
            if scores != ref["controls"][dst]:
                raise ValueError("control mismatch")
            optimal = expected_accuracy(lambda x: likelihood(x, dst), dst)
            if round(optimal, 8) != report["optimal"][dst]:
                raise ValueError("likelihood changed")
            for arm in trial.ARMS:
                for j, budget in enumerate(BUDGETS):
                    entry = ref["targets"][dst][arm][j]
                    for k, view in enumerate((dst, src)):
                        expected = entry[k*2:k*2+2]
                        contract = dict(spec=trial.SPEC, seed=seed, target=dst, arm=arm,
                                        budget=budget, view=view, data=digest, code=code,
                                        scores=expected)
                        path = folder / f"{seed}-{dst}-{arm}-{budget}-{view}.pt"
                        paths.add(path)
                        model = trial.restore(path, contract)
                        x = views["gold"][view][test]
                        counts = trial.score(model, x, y[test], families)
                        exact = expected_accuracy(lambda z: model(z).argmax(1), view)
                        if (counts != expected or round(exact, 8) != ref["expected"][dst][arm][j][k]
                                or exact > optimal + 1e-9):
                            raise ValueError(f"score mismatch in {path.name}")
                        if view == src and arm == "independent" and counts != ref["source"][src]:
                            raise ValueError("source baseline mismatch")
    if paths != set(folder.glob("*.pt")):
        raise ValueError("unexpected model inventory")
    print(f"Verified {len(paths)} standalone readers on CPU.")


def summary(report, seeds=trial.SEEDS):
    for src, dst in (("text", "sensor"), ("sensor", "text")):
        print(f"\n{src} to {dst}, correct / 192 for seeds {seeds}")
        runs = [report["seeds"][str(seed)] for seed in seeds]
        print("source specialist", [sum(r["source"][src]) for r in runs])
        for name in ("majority", "best_single", "likelihood"):
            print(name, [sum(r["controls"][dst][name]) for r in runs])
        print("arm | 0 | 8 | 32 | 128 | first >=80% | worst source change")
        for arm in trial.ARMS:
            rows = [r["targets"][dst][arm] for r in runs]
            counts = list(zip(*[[sum(a[:2]) for a in row] for row in rows], strict=True))
            change = min(sum(a[2:]) - sum(r["source"][src])
                         for r, row in zip(runs, rows) for a in row)
            first = next((b for b, v in zip(BUDGETS, counts) if min(v) >= .8*192), "miss")
            print(arm, *("/".join(map(str, v)) for v in counts), first, change, sep=" | ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", help="verify all saved .pt files too")
    parser.add_argument("--repeat", action="store_true", help="use the second seed set")
    args = parser.parse_args()
    filename = "transfer_repeat.json" if args.repeat else "transfer_trial.json"
    seeds = (71, 89, 107) if args.repeat else trial.SEEDS
    ref = json.loads((trial.HERE / "results" / filename).read_bytes())
    if args.directory:
        torch.set_num_threads(1)
        with torch.inference_mode():
            check(args.directory, ref, seeds)
    summary(ref, seeds)
