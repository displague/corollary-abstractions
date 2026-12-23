"""ADR 0154. Read-only preflight for post-v0.28 fits, including negative controls."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

if __package__:
    from . import check_reader_assets as prior
else:
    import check_reader_assets as prior


# The earlier three directories retain their dedicated verifier and pins.
# A row maps a training receipt to the folder named in its reproduction procedure.
SOURCES = {
    "role-readers": "role_training", "roles-half": "roles_half",
    "roles-third": "roles_third", "role-vectors": "vector_role_training",
    "commitments": "commitment_fit", "repair-intents": "repair_fit",
    "repair-augmented": "repair_augmented", "observer-readers": "observer_fit",
    "judgments": "verbs_fit", "typed-request": "typed_fit",
    "observations": "observation_fit", "observations-controlled": "observation_corrected",
    "inquiry-controlled": "inquiry_fit", "turn-programs": "turn_fit",
    "binding-fits": "binding_fit", "asking-fits": "asking_fit",
    "portion-fits": "portion_fit", "query-fits": "query_fit",
    "plan-fits": "plan_fit", "clause-fits": "clause_fit", "people-fits": "people_fit",
}
SUBGROUPS = {
    "opening-frames": ("opening", "context modifiers joint"),
    "counted": ("counted", "ewt joint modified project project_modified"),
    "balanced": ("balanced", "joint project"),
    "speech": ("speech", "alone collapsed restored"),
    "lexical": ("lexical", "basic grounded noise pairs scrambled signed"),
    "judges": ("judges", "extended joint pointed"),
    "inventory-context": ("inventory_context", "diverse masked repeat"),
}
for folder, (prefix, variants) in SUBGROUPS.items():
    for variant in variants.split():
        SOURCES[f"{folder}/{variant}"] = f"{prefix}_{variant}"

RECEIPTS = "26d6bc1a81763e9f845edf16d96825c756d2d7e9d534e8b4f4d1e929f7f947b0"
DEFERRED = {
    "deferred-fits": ("deferred_fit", "cf43cc00432a68bc9be8774a99a5b95b98e0bfb08024bb72ce20b9cf0529bb6e"),
    "deferred-expanded": ("deferred_expanded", "f6a3379596cc2f4aa5113ad181ada2e03efb4754a9bd13de364b9cc181839f32"),
}
ASSIGNMENTS = {"assignments": ("assignment_fit", "f190fe3ec29313cb85a7b8e3a396ca1317e7c7cd36bedc7faef3698ee1cc4e92")}
COUNT = 286
OLD_SIZE = 19_068_240
RATE_SIZE = OLD_SIZE+811_404
SIZE = RATE_SIZE+189_492
PREFIX = "experiments/results/"


def expected(results, *, historical=False, rates=False):
    """Resolve trusted filenames only after checking the entire receipt collection."""
    if historical and rates:
        raise ValueError("Choose one archive generation")
    for node in (results.absolute(), *results.absolute().parents):
        if node.is_symlink() or (hasattr(node, "is_junction") and node.is_junction()):
            raise ValueError(f"Linked results path {node}")
    entries = prior.expected(results)
    ledgers, pins = {}, {}
    for name in sorted(set(SOURCES.values()) | {"event_fit"}):
        path = results / (name+".json")
        prior._regular(path)
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        pins[name] = sha256(raw).hexdigest()
        ledgers[name] = json.loads(raw, object_pairs_hook=prior._unique)
    if sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() != RECEIPTS:
        raise ValueError("Changed training receipt collection")
    groups = {dest: ledgers[src] for dest, src in SOURCES.items()}
    groups.update({"event-roles/"+variant: row for variant, row in ledgers["event_fit"].items()})
    if not historical:
        sources = DEFERRED if rates else {**DEFERRED, **ASSIGNMENTS}
        for folder, (stem, pin) in sources.items():
            path = results/(stem+".json")
            prior._regular(path)
            raw = path.read_bytes().replace(b"\r\n", b"\n")
            if sha256(raw).hexdigest() != pin:
                raise ValueError(f"Changed {stem} ledger")
            groups[folder] = json.loads(raw, object_pairs_hook=prior._unique)
    for folder, data in groups.items():
        for stem, item in data["weights"].items():
            name = f"{folder}/{stem}.pt"
            digest, size = item["sha256"], item["bytes"]
            if (name in entries or not re.fullmatch("[a-z0-9_-]+", stem)
                    or not re.fullmatch("[0-9a-f]{64}", digest)
                    or type(size) is not int or size < 1):
                raise ValueError(f"Invalid checkpoint entry {name}")
            entries[name] = digest, size
    by_hash = defaultdict(set)
    for name, (digest, _) in entries.items():
        by_hash[digest].add(name)
    duplicates = {frozenset(paths) for paths in by_hash.values() if len(paths) > 1}
    controls = {frozenset(f"{folder}/unlinked-{seed}.pt" for folder in
                          ("observations", "observations-controlled")) for seed in (17, 29, 43)}
    if duplicates != controls:
        raise ValueError("Unexpected sharing between checkpoint sets")
    if len(entries) != (277 if historical else 283 if rates else COUNT):
        raise ValueError("Unexpected inventory size")
    return entries


def verify(results=prior.RESULTS):
    results = Path(results)
    entries = expected(results)
    folders = {name.split("/")[0] for name in entries}
    if not folders <= {p.name for p in results.iterdir()}:
        raise ValueError("Missing checkpoint group")
    found = {p.relative_to(results).as_posix() for folder in folders
             for p in prior._files(results/folder)}
    if found != entries.keys():
        raise ValueError(f"Unexpected roster. Missing {sorted(entries.keys()-found)}, "
                         f"extra {sorted(found-entries.keys())}")
    manifest, size = {}, 0
    for name, (digest, length) in sorted(entries.items()):
        path = results/name
        prior._regular(path)
        with path.open("rb") as stream:
            data = stream.read(SIZE+1 if length is None else length+1)
        if (length is not None and length != len(data)) or sha256(data).hexdigest() != digest:
            raise ValueError(f"Checkpoint mismatch in {name}")
        size += len(data)
        manifest[PREFIX+name] = digest
    if size != SIZE:
        raise ValueError("Incorrect total byte count")
    return manifest


def summary(manifest, *, historical=False, rates=False):
    return dict(paths=len(manifest), distinct_hashes=len(set(manifest.values())),
                bytes=OLD_SIZE if historical else RATE_SIZE if rates else SIZE,
                manifest_sha256=sha256(prior.payload(manifest)).hexdigest())


def check_zip(results, archive, *, historical=False, rates=False):
    """Verify a downloaded bundle from pinned ledgers without extracting it."""
    roster = expected(results, historical=historical, rates=rates)
    entries = {PREFIX+name: row for name, row in roster.items()}
    with ZipFile(archive) as packed:
        if sorted(packed.namelist()) != sorted(entries):
            raise ValueError("Incorrect archive roster")
        if sum(info.file_size for info in packed.infolist()) != (OLD_SIZE if historical else RATE_SIZE if rates else SIZE):
            raise ValueError("Incorrect archive length")
        for info in packed.infolist():
            digest, length = entries[info.filename]
            if (info.orig_filename != info.filename or info.is_dir()
                    or (info.external_attr >> 16) & 0o170000 != 0o100000
                    or (length is not None and info.file_size != length)
                    or sha256(packed.read(info)).hexdigest() != digest):
                raise ValueError(f"Unexpected archive member {info.filename}")
    return {name: row[0] for name, row in entries.items()}


def build(results, archive):
    files = verify(results)
    with ZipFile(archive, "x") as packed:
        for name, digest in files.items():
            path = results/name.removeprefix(PREFIX)
            prior._regular(path)
            data = path.read_bytes()
            if sha256(data).hexdigest() != digest:
                raise ValueError(f"File changed during packaging {name}")
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            packed.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
    if check_zip(results, archive) != files:
        raise ValueError("Inconsistent manifest")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=prior.RESULTS)
    parser.add_argument("--manifest", action="store_true", help="print sorted SHA-256 lines")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--build", type=Path, help="build and verify a new local ZIP")
    options.add_argument("--check-zip", type=Path, help="verify an archive against the training records")
    options.add_argument("--check-0154-zip", type=Path, help="verify only the historical 277-file archive")
    options.add_argument("--check-0155-zip", type=Path, help="verify only the historical 283-file archive")
    args = parser.parse_args()
    if args.build is not None:
        files = build(args.results, args.build)
    elif args.check_zip is not None:
        files = check_zip(args.results, args.check_zip)
    elif args.check_0154_zip is not None:
        files = check_zip(args.results, args.check_0154_zip, historical=True)
    elif args.check_0155_zip is not None:
        files = check_zip(args.results, args.check_0155_zip, rates=True)
    else:
        files = verify(args.results)
    if args.manifest:
        sys.stdout.buffer.write(prior.payload(files))
    else:
        print(json.dumps(summary(files, historical=args.check_0154_zip is not None,
                                 rates=args.check_0155_zip is not None), sort_keys=True))


if __name__ == "__main__":
    main()
