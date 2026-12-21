"""Measure one process-local reuse candidate. No disk store or release verdict."""

from dataclasses import dataclass
from hashlib import sha256
import json
import re
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parent
SOURCE = "paired_episodes.py"
EXPECTED = "results/paired_episodes.json"
# Only this reviewed implementation has a known input closure. A new
# generator needs review, even when its output happens to be identical.
APPROVED = "f3944ad46f86e47c48e6cc8d60147c7b54527ad646170cca5ec6923a2d3d2ea3"
FLAGS = ("-I", "-S", "-B", "-X", "utf8")

# A new isolated worker checks the runtime even for a prospective hit.
# No repository path on sys.path. Only the approved snapshot crosses stdin.
WORKER = r"""
import __future__, argparse, dataclasses, fractions, functools, hashlib, itertools
import json, pathlib, random, sys, types

source, prior = json.load(sys.stdin)
if not (sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.utf8_mode):
    raise RuntimeError("unexpected worker flags")
files = {sys.executable, sys._base_executable}
if sys.platform == "win32":
    files.add(str(pathlib.Path(sys.base_prefix) / ("python%d%d.dll" % sys.version_info[:2])))
modules = []
for name, module in sorted(sys.modules.items()):
    origin = getattr(module, "__file__", None)
    modules.append((name, origin))
    if origin:
        files.add(origin)
    cache = getattr(module, "__cached__", None)
    if cache and pathlib.Path(cache).is_file():
        files.add(cache)
runtime = [sys.version, sys.platform, str(sys.flags), sys.byteorder, modules]
digest = hashlib.sha256(json.dumps(runtime).encode())
for filename in sorted(files):
    digest.update(hashlib.sha256(pathlib.Path(filename).read_bytes()).digest())
key = digest.hexdigest()
if key == prior:
    print("reuse", key)
    sys.exit(0)

# The pinned code has no data files or deferred imports. This is an
# additional tripwire for accidental dependencies, not a sandbox.
def watch(event, args):
    if event in ("open", "import", "os.listdir", "os.scandir", "os.system",
                 "subprocess.Popen") or event.startswith("socket."):
        raise RuntimeError("unexpected report dependency")

module = types.ModuleType("paired_episodes")
sys.modules[module.__name__] = module
sys.addaudithook(watch)
exec(compile(source, "paired_episodes.py", "exec"), module.__dict__)
report = json.dumps(module.report(), indent=2)
print("computed", key)
print(report)
"""


@dataclass(frozen=True)
class Entry:
    inputs: str
    runtime: str
    payload: bytes


def snapshot(root):
    def read(name):
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("need both regular files")
        return path.read_bytes().replace(b"\r\n", b"\n")

    source, expected = read(SOURCE), read(EXPECTED)
    if sha256(source).hexdigest() != APPROVED:
        raise ValueError("unknown generator or dependencies, review before use")
    return source, expected


def launch(args, data=None):
    proc = subprocess.run([sys.executable, *FLAGS, *args], input=data, env={},
                          capture_output=True, check=True, timeout=30)
    if proc.stderr:
        raise ValueError("unexpected worker diagnostic")
    return proc.stdout.replace(b"\r\n", b"\n")


def evaluate(previous=None, root=ROOT):
    """Return the measured report and whether its computation was skipped."""
    source, expected = snapshot(root)
    recipe = [APPROVED, sha256(expected).hexdigest(), WORKER, FLAGS]
    inputs = sha256(json.dumps(recipe).encode()).hexdigest()
    prior = None
    if previous and previous.inputs == inputs and previous.payload == expected:
        prior = previous.runtime
    data = json.dumps([source.decode(), prior]).encode()
    receipt, lf, fresh = launch(["-c", WORKER], data).partition(b"\n")
    match = re.fullmatch(rb"(computed|reuse) ([0-9a-f]{64})", receipt)
    if not match or not lf or snapshot(root) != (source, expected):
        raise ValueError("missing runtime evidence or unstable inputs")
    runtime = match[2].decode()
    if match[1] == b"reuse":
        if fresh or prior != runtime:
            raise ValueError("unrequested or inconsistent reuse")
        return previous, True
    if not fresh or fresh != expected:
        raise ValueError("fresh report differs from reference")
    return Entry(inputs, runtime, fresh), False


def measure(trials=5):
    rows = {name: [] for name in ("ordinary", "empty", "reuse", "forced")}
    for i in range(trials):
        entry = None
        # Keep empty before reuse. Rotate the ordinary command around them.
        order = ["empty", "reuse", "forced"]
        order.insert(i % 4, "ordinary")
        for mode in order:
            start = perf_counter()
            if mode == "ordinary":
                snapshot(ROOT)
                result = launch([str(ROOT / SOURCE)])
                if result != snapshot(ROOT)[1]:
                    raise ValueError("ordinary output mismatch")
            else:
                result, hit = evaluate(entry if mode == "reuse" else None)
                if hit != (mode == "reuse"):
                    raise ValueError("unexpected computation or reuse")
                if mode == "empty":
                    entry = result
                if mode == "forced" and result != entry:
                    raise ValueError("independent run differs")
            rows[mode].append(round((perf_counter() - start) * 1000, 3))
    return {k: dict(ms=v, median_ms=median(v), worst_ms=max(v)) for k, v in rows.items()}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
