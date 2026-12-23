"""Rebuild the 21 post-v0.28 fits from local data in a new directory.

Run python -B -m experiments.reproduce_readers OUTSIDE_CHECKOUT [--install].
Requires the pinned GSM8K main training archive, SVAMP exclusion questions,
PyArrow and CPU Torch. Use Python 3.13.12 with Torch 2.13.0+cu130 to
replicate the original environment. No downloads or edits to training logs.

Prediction before running: all 21 hashes and 1,290,102 bytes reproduce on
the training machine, even with CRLF checkouts. Durations will differ.
An extra file, a linked path or a conflicting final checkpoint should stop
installation before any new weight is written. Use a private scratch parent
and exclusive access to the destination. An I/O failure can leave a partial
installation. Existing files are never overwritten.
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys

if __package__:
    from . import check_reader_assets as assets
else:
    import check_reader_assets as assets


ROOT = Path(__file__).resolve().parents[1]


def _unlinked(path):
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        raise ValueError(f"Linked path: {path}")


def _location(path):
    absolute = Path(path).absolute()
    for node in reversed([absolute, *absolute.parents]):
        _unlinked(node)
    return absolute.resolve()


def _train(directory):
    # Keep the deterministic flags, random state and import paths of the
    # original three commands independent of one another.
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1")
    for command in (
        ["-m", "experiments.owner_choice.reproduce", directory],
        ["experiments/train_addresses.py", "--directory", directory / "address-programs",
         "--report", directory / "address_programs.json"],
        ["-m", "experiments.owner_replay.scope_fit", "--directory", directory / "inventory-properties",
         "--manifest", directory / "inventory_property_training.json"],
    ):
        subprocess.run([sys.executable, "-B", *command], cwd=ROOT, env=env, check=True)


def _report(path, field):
    assets._regular(path)
    data = json.loads(path.read_bytes(), object_pairs_hook=assets._unique)
    if path.name == "choice_training.json":
        # The original ledger mixed LF and CRLF. Accept only byte digests
        # for these two spellings of the sources in this checkout.
        for script in ("owner_choice/learn.py", "train_owners.py"):
            source = ROOT / "experiments" / script
            lf = source.read_bytes().replace(b"\r\n", b"\n")
            hashes = {sha256(b).hexdigest() for b in (lf, lf.replace(b"\n", b"\r\n"))}
            if data["sources_sha256"].pop(source.name) not in hashes:
                raise ValueError(f"Changed training source: {script}")
    else:
        for row in data[field].values():
            seconds = row.pop("seconds")
            if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
                raise ValueError(f"Invalid training time in {path.name}")
    return json.dumps(data, sort_keys=True, allow_nan=False)


def _weights(directory, expected, *, partial=False):
    """Preflight every file, including optional existing installation files."""
    present = {path.name for path in directory.iterdir()}
    blobs = {}
    for group, *_ in assets.GROUPS:
        folder = directory / group
        _unlinked(folder)
        if group not in present:
            if partial and not folder.exists():
                continue
            raise ValueError(f"Missing or misnamed directory: {group}")
        for path in folder.iterdir():
            key = group + "/" + path.name
            if key not in expected:
                raise ValueError(f"Unexpected file: {path}")
            assets._regular(path)
            digest, size = expected[key]
            blob = path.read_bytes()
            if (size is not None and len(blob) != size) or sha256(blob).hexdigest() != digest:
                raise ValueError(f"Changed checkpoint: {path}")
            blobs[key] = blob
    if not partial and blobs.keys() != expected.keys():
        raise ValueError(f"Missing checkpoints: {sorted(expected.keys() - blobs.keys())}")
    return blobs


def reproduce(directory, *, install=False, results=assets.RESULTS):
    directory = _location(directory)
    if directory.is_relative_to(ROOT):
        raise ValueError("Choose a new directory outside the checkout")
    if directory.exists():
        raise FileExistsError(directory)
    results = _location(results)
    expected = assets.expected(results)
    _train(directory)  # The first recipe creates directory with exist_ok=False.
    _unlinked(directory)
    roster = {name for group, ledger, *_ in assets.GROUPS for name in (group, ledger + ".json")}
    if {p.name for p in directory.iterdir()} != roster:
        raise ValueError("Unexpected scratch contents")
    for _, ledger, field, *_ in assets.GROUPS:
        file = ledger + ".json"
        if _report(results / file, field) != _report(directory / file, field):
            raise ValueError(f"Training evidence differs: {file}")
    blobs = _weights(directory, expected)
    manifest = {"experiments/results/" + k: digest for k, (digest, _) in expected.items()}
    copied = 0
    if install:
        existing = _weights(results, expected, partial=True)
        for key in sorted(blobs.keys() - existing.keys()):
            target = results / key
            target.parent.mkdir(exist_ok=True)
            _unlinked(target.parent)
            with target.open("xb") as stream:
                stream.write(blobs[key])
            copied += 1
        if assets.verify(results) != manifest:
            raise ValueError("Installed set differs from frozen manifest")
    return dict(checkpoints=len(blobs), raw_bytes=sum(map(len, blobs.values())), installed=copied,
                manifest_sha256=sha256(assets.payload(manifest)).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New scratch directory outside this checkout")
    parser.add_argument("--install", action="store_true", help="Copy only absent verified checkpoints")
    args = parser.parse_args()
    print(json.dumps(reproduce(args.directory, install=args.install), sort_keys=True))
