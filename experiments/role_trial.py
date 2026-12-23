"""Run each of the independently pinned readers on the identical requests.

No sorting by score, domain-specific constraints or task-specific decoding.
Run after fitting and freezing all models. No training dependencies at load.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

import role_reader as roles
import role_score


HERE = Path(__file__).resolve().parent
RESULTS = HERE/"results"
MANIFEST = "389aa500ceba97b523073df5d87e0c8d0e9c0467ccbd84319a336301c6950a0b"


def verify(directory=RESULTS/"role-readers", manifest=RESULTS/"role_training.json",
           *, pin=MANIFEST, arms=roles.ARMS):
    raw = manifest.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Changed role ledger")
    info = json.loads(raw)
    keys = [f"{arm}-{seed}" for arm in arms for seed in roles.SEEDS]
    expected = set(keys)
    if (info["format"] != roles.FORMAT or info["weights"].keys() != expected
            or {p.name for p in directory.iterdir()} != {k+".pt" for k in keys}):
        raise ValueError("Changed role roster")
    verified = {}
    for key in keys:
        path = directory/(key+".pt")
        stat = path.stat()
        row = info["weights"][key]
        if (path.is_symlink() or not path.is_file() or stat.st_nlink != 1 or stat.st_size != row["bytes"]
                or sha256(path.read_bytes()).hexdigest() != row["sha256"]):
            raise ValueError("Changed role file")
        verified[key] = (path, row)
    if len({r["sha256"] for _, r in verified.values()}) != len(keys):
        raise ValueError("Expected independent roles")
    return verified


def previous(infer):
    """Count both sides, including every refusal and failed execution."""
    from question_order import challenge
    questions, gold = challenge()
    outcomes = [infer(raw) for raw in questions]
    right = [type(v) is int and v == y for (v, _), (_, y) in zip(outcomes, gold, strict=True)]
    exact = [p == t for (_, p), (t, _) in zip(outcomes, gold, strict=True)]

    def pairs(hits):
        return sum(x and y for x, y in zip(hits[::2], hits[1::2], strict=True))

    return dict(right=sum(right), pairs=pairs(right), exact=sum(exact), programs=pairs(exact),
                missing=sum(v == "missing" for v, _ in outcomes),
                unscored=sum(v is None for v, _ in outcomes),
                wrong_numbers=sum(type(v) is int for v, _ in outcomes)-sum(right))


def measure():
    results = {}
    for key, (path, record) in verify().items():
        start = perf_counter_ns()
        model = roles.load(path.read_bytes(), key, record)
        load_ms = round((perf_counter_ns()-start)/1e6, 4)
        results[key] = dict(load_ms=load_ms, fresh=role_score.fresh(model.infer),
                            public=role_score.public(model.infer), previous=previous(model.infer))
        print(key, file=sys.stderr, flush=True)
    return dict(manifest=MANIFEST, torch=torch.__version__, threads=torch.get_num_threads(),
                python=sys.version.split()[0], methods=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")) as dial:
        if args.verify:
            records = verify()
            print(len(records), "independent files,", sum(r["bytes"] for _, r in records.values()), "bytes")
        else:
            print(json.dumps(measure(), sort_keys=True, indent=2))
        dial.assert_not_called()
