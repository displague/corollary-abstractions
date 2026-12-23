"""Verify the three post-v0.28 reader groups without deserializing weights.

Expect 21 distinct checkpoints, six for owner choice, nine for question
order and six for inventory properties. The 57 v0.28 fits remain separate.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

if __package__:
    from .check_next_assets import RESULTS, _files, _unique
else:
    from check_next_assets import RESULTS, _files, _unique


# Directory, training ledger, mapping, suffix on ledger keys, arms, LF SHA-256.
GROUPS = (
    ("choice-readers", "choice_training", "checkpoints", ".pt", "shape words",
     "93f121c266555dc4c6a9e4d0ba62bc09b6ecd7002ea84f5c42ba214130a285f0"),
    ("address-programs", "address_programs", "weights", "", "zero statement query",
     "d0bde6a741e3370bead0e00eacab76341769c46ba92c137594f4b4198d938c49"),
    ("inventory-properties", "inventory_property_training", "checkpoints", "", "words shape",
     "633320a7d824b851a9b98c23290ecb655726696e86f41798d978c78a38fb13d4"),
)


def _regular(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Expected unlinked regular file: {path}")


def expected(results: Path = RESULTS):
    """Check the committed ledgers independently of installed checkpoints."""
    if results.is_symlink() or (hasattr(results, "is_junction") and results.is_junction()):
        raise ValueError("Linked results directory")
    entries = {}
    digests = set()
    for directory, ledger, field, suffix, arms, pin in GROUPS:
        path = results / (ledger + ".json")
        _regular(path)
        text = path.read_bytes().replace(b"\r\n", b"\n")
        if sha256(text).hexdigest() != pin:
            raise ValueError(f"Changed ledger {path.name}")
        rows = json.loads(text, object_pairs_hook=_unique)[field]
        keys = {f"{arm}-{seed}{suffix}" for arm in arms.split() for seed in (11, 23, 47)}
        if rows.keys() != keys:
            raise ValueError(f"Unexpected checkpoint roster in {path.name}")
        for key, row in rows.items():
            name = directory + "/" + key.removesuffix(".pt") + ".pt"
            digest = row["sha256"]
            if not re.fullmatch("[0-9a-f]{64}", digest) or digest in digests or name in entries:
                raise ValueError(f"Invalid or duplicate checkpoint {name}")
            # The older owner-choice ledger provides a digest only.
            size = row.get("bytes")
            if ledger != "choice_training" and (type(size) is not int or size <= 0):
                raise ValueError(f"Invalid byte count for {name}")
            entries[name] = (digest, size)
            digests.add(digest)
    if len(entries) != 21:
        raise ValueError(f"Expected 21 checkpoints, got {len(entries)}")
    return entries


def verify(results: Path = RESULTS) -> dict[str, str]:
    """Return the same sorted path-to-digest mapping as check_next_assets."""
    entries = expected(results)
    actual = set()
    folders = {p.name for p in results.iterdir()}
    for directory, *_ in GROUPS:
        if directory not in folders or not (results / directory).is_dir():
            raise ValueError(f"Missing checkpoint directory {directory}")
        actual.update(p.relative_to(results).as_posix() for p in _files(results / directory))
    if actual != entries.keys():
        raise ValueError(f"Missing {sorted(entries.keys() - actual)}, "
                         f"extra {sorted(actual - entries.keys())}")
    manifest = {}
    for name, (digest, size) in sorted(entries.items()):
        path = results / name
        _regular(path)
        if size is not None and path.stat().st_size != size:
            raise ValueError(f"Checkpoint byte count mismatch: {name}")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checkpoint hash mismatch: {name}")
        manifest["experiments/results/" + name] = digest
    return manifest


def payload(files):
    return "".join(f"{digest}  {name}\n" for name, digest in sorted(files.items())).encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--manifest", action="store_true", help="emit verified SHA-256 lines")
    args = parser.parse_args()
    files = verify(args.results)
    data = payload(files)
    if args.manifest:
        sys.stdout.buffer.write(data)
    else:
        size = sum((args.results / k.removeprefix("experiments/results/")).stat().st_size for k in files)
        print(json.dumps(dict(checkpoints=len(files), groups=len(GROUPS), raw_bytes=size,
                              manifest_sha256=sha256(data).hexdigest()), sort_keys=True))


if __name__ == "__main__":
    main()
