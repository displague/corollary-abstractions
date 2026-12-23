"""Rebuild or verify 28 frozen role checkpoints with local data only.

From the root, run python -B -m experiments.reproduce_roles --verify
or provide a NEW directory outside the checkout and optionally --install.
Use the Python 3.13 training environment with PyArrow and Torch 2.13.
The vector recipe uses --encoder-python (default python on PATH) with
Python 3.14, Torch 2.10, Transformers 5.13.1 and the cached MiniLM model.
The pinned GSM8K, public-chat and role-source archives must be in place.

Prediction before rebuilding: all 28 files match the four ledgers and total
3,673,812 bytes on the original machine. Only elapsed times may differ.
Use a private scratch parent and exclusive access during installation.
A failed write can leave a partial set. Existing files are never replaced.
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from unittest.mock import patch

if __package__:
    from . import check_reader_assets as assets
else:
    import check_reader_assets as assets


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _groups():
    """Use the same pins and rosters as the trials, without loading fits."""
    # Two trials run as scripts and the vector trial runs as a module.
    with patch.object(sys, "path", [str(HERE), str(ROOT), *sys.path]):
        import role_trial as original
        import role_sources_trial as sources
        from experiments import vector_role_trial as vectors

    def keys(arms):
        return {f"{arm}-{seed}" for arm in arms for seed in original.roles.SEEDS}

    return {
        "role-readers": ("role_training.json", original.MANIFEST, keys(original.roles.ARMS)),
        **{"roles-"+k: (f"roles_{k}.json", pin, keys(arms))
           for k, (pin, arms) in sources.PINS.items()},
        "role-vectors": ("vector_role_training.json", vectors.PIN, set(vectors.vectors.ARMS)),
    }


def _unlinked(path):
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        raise ValueError(f"Linked path: {path}")


def _location(path):
    absolute = Path(path).absolute()
    for node in reversed([absolute, *absolute.parents]):
        _unlinked(node)
    return absolute.resolve()


def _read(path, pin=None):
    assets._regular(path)
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Changed ledger: {path.name}")
    return json.loads(raw, object_pairs_hook=assets._unique)


def _evidence(data, vector):
    """Compare all recorded provenance and weights, except machine timings."""
    def discard(row, key):
        elapsed = row.pop(key)
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError(f"Invalid time: {key}")

    if vector:
        discard(data, "load_s")
    for row in data["weights"].values():
        for key in (("features_s", "fit_s") if vector else ("seconds",)):
            discard(row, key)
    return json.dumps(data, sort_keys=True, allow_nan=False)


def _expected(results, groups):
    expected, evidence = {}, {}
    for name, (file, pin, keys) in groups.items():
        info = _read(results / file, pin)
        if info["weights"].keys() != keys:
            raise ValueError(f"Changed roster: {file}")
        for key, row in info["weights"].items():
            digest, size = row["sha256"], row["bytes"]
            if not re.fullmatch("[0-9a-f]{64}", digest) or type(size) is not int or size <= 0:
                raise ValueError(f"Invalid entry: {key}")
            expected[f"{name}/{key}.pt"] = digest, size
        evidence[name] = _evidence(info, name == "role-vectors")
    if len(expected) != 28 or len({digest for digest, _ in expected.values()}) != 28:
        raise ValueError("Expected 28 distinct weights")
    return expected, evidence


def _weights(locations, expected, *, partial=False):
    """Preflight all paths and bytes, retaining only the verified snapshots."""
    blobs = {}
    for name, folder in locations.items():
        _unlinked(folder)
        if folder.name not in {p.name for p in folder.parent.iterdir()}:
            if partial and not folder.exists():
                continue
            raise ValueError(f"Missing or misnamed directory: {folder}")
        for path in folder.iterdir():
            key = name + "/" + path.name
            if key not in expected:
                raise ValueError(f"Unexpected file: {path}")
            assets._regular(path)
            digest, size = expected[key]
            if path.stat().st_size != size or sha256(blob := path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed checkpoint: {key}")
            blobs[key] = blob
    if not partial and blobs.keys() != expected.keys():
        raise ValueError(f"Missing checkpoints: {sorted(expected.keys() - blobs.keys())}")
    return blobs


def _train(directory, encoder_python):
    encoder = shutil.which(encoder_python)
    if not encoder:
        raise FileNotFoundError(f"Missing encoder interpreter: {encoder_python}")
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="",
               HF_HUB_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    # A Windows venv launcher can export its own base runtime. Let each
    # executable locate its standard library, especially across minor versions.
    env.pop("PYTHONHOME", None)

    def run(python, *args, stdout=None):
        subprocess.run([python, "-B", "-X", "utf8", *args], cwd=ROOT, env=env, check=True, stdout=stdout)

    run(sys.executable, "experiments/fit_roles.py", directory/"role-readers",
        directory/"role_training.json")
    run(sys.executable, "experiments/fit_role_sources.py", directory/"sources")
    with (directory/"vector_role_training.json").open("xb") as report:
        run(Path(encoder).absolute(), "-m", "experiments.role_vectors", directory/"role-vectors",
            "--training-python", sys.executable, stdout=report)


def _rebuilt(directory, groups, expected, evidence):
    # The two screening arms share a recipe with its own output layout.
    _unlinked(directory)
    _unlinked(directory/"sources")
    locations, roster = {}, {directory: {"sources"}, directory/"sources": set()}
    for name, (file, _, _) in groups.items():
        if name.startswith("roles-"):
            folder = directory/"sources"/name.removeprefix("roles-")
            report = folder.with_suffix(".json")
        else:
            folder, report = directory/name, directory/file
        locations[name] = folder
        roster[folder.parent].update((folder.name, report.name))
        if _evidence(_read(report), name == "role-vectors") != evidence[name]:
            raise ValueError(f"Training evidence differs: {name}")
    for path, entries in roster.items():
        if {p.name for p in path.iterdir()} != entries:
            raise ValueError(f"Unexpected scratch contents: {path}")
    return _weights(locations, expected)


def _summary(expected, installed):
    files = {"experiments/results/"+k: digest for k, (digest, _) in expected.items()}
    return dict(checkpoints=len(files), raw_bytes=sum(size for _, size in expected.values()),
                manifest_sha256=sha256(assets.payload(files)).hexdigest(), installed=installed)


def verify(results=assets.RESULTS):
    results = _location(results)
    groups = _groups()
    expected, _ = _expected(results, groups)
    _weights({name: results/name for name in groups}, expected)
    return _summary(expected, 0)


def reproduce(directory, *, encoder_python="python", install=False, results=assets.RESULTS):
    directory = _location(directory)
    if directory.is_relative_to(ROOT):
        raise ValueError("Choose a new directory outside the checkout")
    results = _location(results)
    groups = _groups()
    expected, evidence = _expected(results, groups)
    targets = {name: results/name for name in groups}
    if install:
        _weights(targets, expected, partial=True)
    directory.mkdir(parents=True, exist_ok=False)
    _train(directory, encoder_python)
    blobs = _rebuilt(directory, groups, expected, evidence)
    copied = 0
    if install:
        existing = _weights(targets, expected, partial=True)
        for key in sorted(blobs.keys() - existing.keys()):
            target = results/key
            target.parent.mkdir(exist_ok=True)
            _unlinked(target.parent)
            with target.open("xb") as stream:
                stream.write(blobs[key])
            copied += 1
        _weights(targets, expected)
    return _summary(expected, copied)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("--verify", action="store_true", help="Check installed weights without training")
    parser.add_argument("--install", action="store_true", help="Copy only absent, exact weights")
    parser.add_argument("--encoder-python", default="python", help="Path to the vector interpreter")
    args = parser.parse_args()
    if args.verify:
        if args.directory or args.install:
            parser.error("--verify takes no directory or --install")
        result = verify()
    else:
        if args.directory is None:
            parser.error("supply a new directory for the rebuilt weights")
        result = reproduce(args.directory, encoder_python=args.encoder_python, install=args.install)
    print(json.dumps(result, sort_keys=True))
