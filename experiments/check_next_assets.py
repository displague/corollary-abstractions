"""Verify the 57 v0.28 checkpoint candidates without reading any model as code.

Expect 57 distinct hashes over 7,764,810 bytes. Missing or extra checkpoints
in these ten directories must fail. Prior dependencies stay in earlier releases.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


RESULTS = Path(__file__).resolve().parent / "results"
# Local directory, evidence ledger, expected variants, SHA-256 of canonical LF JSON.
GROUPS = (
    ("amount-readers", "amount_trial", "attention local",
     "b3b690beb821329b4f35240ad7ceea4937c3cbe24f8668277a47f7f46ab39060"),
    ("linked-readers", "linked_trial", "attention",
     "de2f9bd377dd6071513837def61fbde96c7efde248999eac992e90c56f320e22"),
    ("direction-readers", "direction_trial", "attention",
     "546745af81b90401b2d9bf1d54ccedfe23ab708eeee6c1124c9561aa1674d71a"),
    ("participant-readers", "participant_trial", "closed external",
     "ef5405fd95cb8b39018d6c3446de58ec7086f33350b379c6657953b57a10bbc8"),
    ("alignment-readers", "alignment_trial", "aligned direct",
     "875831fc8a386d8679c1f45e9a2ce0f0fe018d8be8646272ff91fc07fa49d8b9"),
    ("operation-readers", "operation_trial", "blind words",
     "70e591117019429bca32325e0ed76f46975553092fac0166710ec6f9dc558990"),
    ("inventory-readers", "inventory_trial", "shape words",
     "1934f018e8788830e5693a4d9f5a4c98ea34f35e6185e9acc69b11f71f7c659a"),
    ("transfer-roles", "transfer_roles", "shape words",
     "5ac2549d69e8b12d2d3c4f6f934a6e6471a956ccdaabd7d70f9179c9eb724ad5"),
    ("requested-units", "requested_units", "shape words",
     "3bb0c4ecccd7dee36d739085bbd5e7729332301b450ac27b0a1b8053a7ae7b08"),
    ("requested-programs", "requested_programs", "words shape context",
     "153f5e73d0b64b50ab645b7761efcf50bc35563565d3d6f669a4713b67bb9e8d"),
)


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Repeated key in evidence ledger")
    return data


def _entries(results, directory, report, variants, pin):
    path = results / (report + ".json")
    text = path.read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != pin:
        raise ValueError(f"Changed ledger {path.name}")
    data = json.loads(text, object_pairs_hook=_unique)
    if "hashes" in data:
        # Earlier readers are dependencies in these ledgers. Select only the new fits.
        entries = {name: digest for name, digest in data["hashes"].items()
                   if name.startswith(directory + "/")}
    else:
        entries = {f"{directory}/{key}.pt": meta["sha256"]
                   for key, meta in data["weights"].items()}
    names = {f"{directory}/{arm}-{seed}.pt"
             for arm in variants.split() for seed in (11, 23, 47)}
    if names != entries.keys():
        raise ValueError(f"Unexpected ledger paths in {path.name}: {sorted(names ^ entries.keys())}")
    return entries


def _files(folder):
    # iterdir reports inaccessible subdirectories, which a glob can silently skip.
    if folder.is_symlink() or (hasattr(folder, "is_junction") and folder.is_junction()):
        raise ValueError(f"Linked directory in checkpoint set: {folder}")
    for path in folder.iterdir():
        if path.is_dir():
            yield from _files(path)
        elif path.name.lower().endswith(".pt"):
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Expected regular checkpoint: {path}")
            yield path


def verify(results: Path = RESULTS) -> dict[str, str]:
    """Return a sorted map from repository-relative POSIX path to verified SHA-256."""
    manifest = {}
    names = {p.name for p in results.iterdir()}
    for directory, report, variants, pin in GROUPS:
        expected = _entries(results, directory, report, variants, pin)
        if directory not in names:
            raise ValueError(f"Missing checkpoint directory {directory}")
        actual = {p.relative_to(results).as_posix() for p in _files(results / directory)}
        if expected.keys() != actual:
            raise ValueError(f"Missing {sorted(expected.keys() - actual)}, "
                             f"extra {sorted(actual - expected.keys())}")
        for name, digest in expected.items():
            key = "experiments/results/" + name
            if key in manifest or digest in manifest.values():
                raise ValueError(f"Duplicate checkpoint {key}")
            if (not re.fullmatch("[0-9a-f]{64}", digest)
                    or sha256((results / name).read_bytes()).hexdigest() != digest):
                raise ValueError(f"Checkpoint hash mismatch: {key}")
            manifest[key] = digest
    if len(manifest) != 57:
        raise ValueError(f"Expected 57 checkpoints, got {len(manifest)}")
    return dict(sorted(manifest.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--manifest", action="store_true", help="emit verified SHA-256 lines")
    args = parser.parse_args()
    files = verify(args.results)
    payload = "".join(f"{digest}  {path}\n" for path, digest in files.items()).encode("ascii")
    if args.manifest:
        sys.stdout.buffer.write(payload)
    else:
        print(json.dumps(dict(checkpoints=len(files), groups=len(GROUPS),
                              manifest_sha256=sha256(payload).hexdigest()), sort_keys=True))


if __name__ == "__main__":
    main()
