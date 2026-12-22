"""Opt-in differential timing of the writer's snapshot helper on disposable trees."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import TemporaryDirectory, gettempdir
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import write_stage as writer  # noqa: E402


def _private(info, directory):
    """Reject links, reparse points and shared files, including parent directories."""
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (not expected(info.st_mode) or (not directory and info.st_nlink != 1)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("Expected private ordinary files and directories")


def _check_tree(root):
    # The probe covers the current two-level data layout only. Validate even
    # unexpected entries before subsequent snapshots can follow them.
    _private(root.lstat(), True)
    with os.scandir(root) as folders:
        for folder in folders:
            _private(folder.stat(follow_symlinks=False), True)
            with os.scandir(folder.path) as files:
                for file in files:
                    # Windows DirEntry.stat() may report zero for st_nlink.
                    _private(os.lstat(file.path), False)


def _guard(snapshot, root):
    if (root.resolve().is_relative_to(ROOT) or root.resolve().parent != Path(gettempdir()).resolve()
            or not root.name.startswith("corollary-restore-")):
        raise ValueError("Expected a disposable directory outside the checkout")
    _check_tree(root)
    seen = set()
    for name, content in snapshot.items():
        if (not isinstance(content, bytes) or not isinstance(name, str)
                or not re.fullmatch(r"[a-z0-9_]+/[a-zA-Z0-9_][a-zA-Z0-9_.-]*\.json", name)
                or name.lower() in seen or any(
                    re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[1-9]", part.split(".")[0].lower())
                    for part in name.split("/"))):
            raise ValueError("Expected a unique relative corpus path and raw bytes")
        seen.add(name.lower())


def measure(snapshot, root, selective):
    """Count actual successful payloads, including writes of equal bytes."""
    reads, writes = {}, {}

    class CountedPath(type(root)):
        def read_bytes(self):
            data = super().read_bytes()
            key = self.relative_to(root).as_posix()
            if key in reads:
                raise ValueError("Repeated read")
            reads[key] = len(data)
            return data

        def write_bytes(self, data):
            count = super().write_bytes(data)
            key = self.relative_to(root).as_posix()
            if count != len(data) or key in writes:
                raise ValueError("Short or repeated write")
            writes[key] = count
            return count

    dest = CountedPath(root)
    start = perf_counter_ns()
    _guard(snapshot, dest)
    pending = snapshot
    if selective:
        pending = {}
        for name, content in snapshot.items():
            try:
                if (dest / name).read_bytes() == content:
                    continue
            except FileNotFoundError:
                pass
            pending[name] = content
    writer._restore_snapshot(pending, dest)
    elapsed = perf_counter_ns()-start
    return dict(elapsed_ns=elapsed, reads=reads, writes=writes)


def verify(root, snapshot, digest):
    _check_tree(root)
    current = writer._corpus_snapshot(root)
    actual = writer.working_tree_digest(root)
    if current != snapshot or actual != digest:
        raise ValueError("Restore differs from the source tree")


def _damage(root, edited, deleted):
    path = root / edited
    info = path.stat()
    with path.open("r+b") as file:
        byte = file.read(1)
        file.seek(0)
        file.write(bytes([byte[0] ^ 1]))
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
    after = path.stat()
    if (info.st_size, info.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("Could not preserve size and modification time")
    (root / deleted).unlink()


def trial(snapshot, digest, selective, edited, deleted):
    """One empty tree becomes an unchanged tree and then a damaged one."""
    if edited == deleted or not snapshot.get(edited) or deleted not in snapshot:
        raise ValueError("Expected distinct known files and a nonempty edit target")
    sizes = {k: len(v) for k, v in snapshot.items()}
    samples = {}
    with TemporaryDirectory(prefix="corollary-restore-") as directory:
        root = Path(directory)
        for state in ("empty", "unchanged", "damaged"):
            if state == "damaged":
                _damage(root, edited, deleted)
                if (root / edited).read_bytes() == snapshot[edited] or (root / deleted).exists():
                    raise ValueError("Damage control failed")
            row = measure(snapshot, root, selective)
            verify(root, snapshot, digest)
            expected_reads, expected_writes = {}, sizes
            if selective and state != "empty":
                expected_reads = sizes.copy()
                expected_writes = {}
                if state == "damaged":
                    del expected_reads[deleted]
                    expected_writes = {k: sizes[k] for k in (edited, deleted)}
            if row["writes"] != expected_writes or row["reads"] != expected_reads:
                raise ValueError(f"Unexpected logical I/O for {state}")
            samples[state] = dict(elapsed_ns=row["elapsed_ns"],
                                  reads=len(row["reads"]), read_bytes=sum(row["reads"].values()),
                                  writes=len(row["writes"]), written_bytes=sum(row["writes"].values()))
    return samples


def run():
    source = ROOT / "data"
    _check_tree(source)
    snapshot = writer._corpus_snapshot(source)
    digest = writer.working_tree_digest(source)
    available = sorted((len(v), k) for k, v in snapshot.items() if v)
    edited = available[0][1]
    deleted = next(k for _, k in available if Path(k).parent != Path(edited).parent)
    rows = []
    for order in (("ordinary", "selective"), ("selective", "ordinary")):
        for name in order:
            samples = trial(snapshot, digest, name == "selective", edited, deleted)
            rows.append(dict(method=name, samples=samples))
    verify(source, snapshot, digest)
    return dict(platform=sys.platform, python=sys.version.split()[0], digest=digest,
                edited=edited, deleted=deleted, runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", required=True,
                        help="restore real corpus bytes in four temporary trees")
    parser.parse_args()
    print(json.dumps(run(), indent=2))
