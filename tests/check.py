"""Run the Python suite in parallel, keep what passed, and resume.

    python tests/check.py --clone          every test, in a private copy of HEAD
    python tests/check.py --clone --fresh  the same, reusing no earlier pass
    python tests/check.py test_tally       some modules, here

A pass is reused only while every repository file that part opened is
unchanged. A part that starts another program or loads a library from here
reads more than this can see, so it depends on the whole tree. Adding or
deleting any tracked file drops every reuse, because a test can list a folder
or ask whether a file exists. Failures run first. The private copy builds and
qualifies the Rust session, so the live chat and API tests run there too.

Two things make this fast. Slow modules run as separate parts. And
`match_signatures.shape_resort`, a pure function that takes 50 s over the
corpus and that one module repeats 117 times, is remembered by its source,
Python version and exact argument. Each run recomputes a sample and stops
on any difference.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures as futures
import hashlib
import json
import marshal
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPLIT_SECONDS = 45
WHOLE = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
         "_winapi.CreateProcess", "os.startfile", "ctypes.dlopen"}
# Every test here pays for its own copy of the corpus, so each runs alone.
BY_TEST = {"test_write_stage"}


def git(*args, root=ROOT):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                          encoding="utf-8").stdout


def store():
    path = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "check"
    path.mkdir(exist_ok=True)
    return path


def tree(root=ROOT):
    """Every tracked or new file and the hash of what it holds now."""
    files = {}
    for row in git("ls-files", "-s", "-z", root=root).split("\0"):
        if row:
            meta, name = row.split("\t", 1)
            files[name] = meta.split()[1]
    for row in git("status", "--porcelain", "-uall", "--no-renames", "-z", root=root).split("\0"):
        if row:
            name = row[3:]
            path = root / name
            files.pop(name, None)
            if path.is_file():
                files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


# --- remembered matcher work -------------------------------------------------

def memo_file(root=ROOT):
    source = (root / "scripts/match_signatures.py").read_bytes()
    return store() / f"shapes-{hashlib.sha256(source + sys.version.encode()).hexdigest()[:20]}.bin"


def install_memo(path, matcher):
    """Remember shape_resort by the printed argument, so 1 and 1.0 stay apart."""
    known = marshal.loads(path.read_bytes()) if path.is_file() else {}
    real, default = matcher.shape_resort, matcher.COMMUTATIVE_CALL_HEADS

    def shape_resort(node, commutative_calls=None):
        calls = default if commutative_calls is None else commutative_calls
        key = repr((node, sorted(calls), matcher.SHAPE_ARRANGEMENT_BUDGET))
        if key not in known:
            known[key] = real(node, commutative_calls)
        return known[key]

    shape_resort.__wrapped__ = real
    matcher.shape_resort = shape_resort
    return known, real


def prepare_memo(root=ROOT):
    sys.path.insert(0, str(root / "scripts"))
    import match_signatures as matcher
    path = memo_file(root)
    if path.is_file():
        # Recompute a sample of the stored answers with the real function.
        known = marshal.loads(path.read_bytes())
        rows = random.SystemRandom().sample(sorted(known), min(150, len(known)))
        for key in rows:
            node, calls, _ = ast.literal_eval(key)
            if repr(matcher.shape_resort(node, set(calls))) != repr(known[key]):
                path.unlink()
                raise SystemExit("A remembered shape differs from a fresh one. Deleted the store.")
        return f"{len(known)} remembered shapes, {len(rows)} recomputed and equal"
    known, _ = install_memo(path, matcher)
    matcher.load_nodes(root / "data")
    temporary = path.with_suffix(f".{os.getpid()}")
    temporary.write_bytes(marshal.dumps(known))
    os.replace(temporary, path)
    return f"{len(known)} shapes computed"


# --- one part, in its own process --------------------------------------------

def worker(names, memo, out):
    seen, whole = set(), set()
    base = str(ROOT).lower().replace("\\", "/") + "/"

    def note(value):
        if isinstance(value, bytes):
            value = os.fsdecode(value)
        if isinstance(value, (str, os.PathLike)):
            path = os.path.abspath(os.fspath(value)).replace("\\", "/")
            if path.lower().startswith(base):
                return path[len(base):]
        return None

    def hook(event, args):
        if event == "open":
            name = note(args[0])
            if name:
                seen.add(name)
        elif event == "ctypes.dlopen":
            # Libraries outside this folder are not part of the change.
            if args and args[0] and (note(args[0]) or not os.path.isabs(os.fspath(args[0]))):
                whole.add(event)
        elif event in WHOLE:
            whole.add(event)

    sys.addaudithook(hook)
    sys.path[:0] = [str(ROOT)]
    module = names[0].split(".")[0]
    text = (ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8")
    if memo and re.search(r"match_signatures|decompose|specialize|write_stage|harness|session|serve_chat", text):
        sys.path.insert(1, str(ROOT / "scripts"))
        import match_signatures
        install_memo(Path(memo), match_signatures)
    loader = unittest.TestLoader()
    total = loader.loadTestsFromName("tests." + module).countTestCases()
    suite = loader.loadTestsFromNames(["tests." + name for name in names])
    whole.discard("lists a directory")  # what importing did, before any test
    started = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    files = set()
    for name in seen:
        match = re.fullmatch(r"(.*?)__pycache__/([^/]+)\.cpython-\d+\.pyc(\.\d+)?", name)
        files.add(match[1] + match[2] + ".py" if match else name)
    # A class or module skipped as a whole never starts its tests.
    group = any(str(test).startswith(("setUpClass", "setUpModule")) for test, _ in result.skipped)
    asked = suite.countTestCases()
    Path(out).write_text(json.dumps({
        "ran": result.testsRun, "asked": asked, "never_started": asked - result.testsRun if group else 0, "module_total": total,
        "skipped": len(result.skipped),
        "failures": len(result.failures) + len(result.unexpectedSuccesses),
        "errors": len(result.errors), "seconds": round(time.perf_counter() - started, 1),
        "files": sorted(files), "whole": sorted(whole),
    }), encoding="utf-8")
    raise SystemExit(not result.wasSuccessful())


# --- the coordinator ---------------------------------------------------------

def classes(module):
    """Top-level classes with their own or inherited-in-file tests."""
    body = ast.parse((ROOT / "tests" / f"{module}.py").read_text(encoding="utf-8")).body
    found = {}
    for node in body:
        if isinstance(node, ast.ClassDef):
            tests = [x.name for x in node.body
                     if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith("test")]
            for parent in node.bases:
                tests += [t for t in found.get(getattr(parent, "id", ""), []) if t not in tests]
            found[node.name] = tests
    return {name: tests for name, tests in found.items() if tests}


def parts(module, seconds):
    if module in BY_TEST:
        return [f"{module}.{c}.{t}" for c, tests in classes(module).items() for t in tests]
    if seconds > SPLIT_SECONDS and len(classes(module)) > 1:
        return [f"{module}.{c}" for c in classes(module)]
    return [module]


def free_gib():
    if os.name != "nt":
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
    import ctypes
    data = (ctypes.c_ulonglong * 8)()
    ctypes.cast(data, ctypes.POINTER(ctypes.c_ulong))[0] = 64
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(data))
    return data[2] / 2**30


def reusable(old, files, whole_key, names_key):
    if not old or not old["ok"] or old["names"] != names_key or old["python"] != sys.version:
        return False
    if old["whole"]:
        return old["tree"] == whole_key
    return all(files.get(name) == value for name, value in old["files"].items())


def private_clone():
    """A copy of HEAD nobody edits. Several tests fail if the tree moves."""
    if git("status", "--porcelain").strip():
        raise SystemExit("Commit first: a private copy holds only committed files.")
    head = git("rev-parse", "HEAD").strip()
    place = Path(tempfile.gettempdir()) / "corollary-check" / head[:12]
    if not place.is_dir():
        place.parent.mkdir(exist_ok=True)
        building = place.with_name(f"{place.name}.{os.getpid()}")
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(building)], check=True)
        subprocess.run(["git", "checkout", "-q", "--detach", head], cwd=building, check=True)
        main = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent
        for home in dict.fromkeys((main, ROOT)):
            if (home / "data_sources/archives").is_dir():
                shutil.copytree(home / "data_sources/archives", building / "data_sources/archives", dirs_exist_ok=True)
        building.rename(place)
    if git("status", "--porcelain", root=place).strip():
        raise SystemExit(f"{place} was changed. Look at it, then remove it.")
    # Without the Rust session the live chat and API tests skip themselves.
    crate = place / "experiments/rust_executor/Cargo.toml"
    if crate.is_file():
        for command in (["cargo", "build", "--release", "--manifest-path", str(crate)],
                        [sys.executable, str(place / "scripts/ordinary_native.py"), "--qualify"]):
            done = subprocess.run(command, cwd=place, capture_output=True, encoding="utf-8", errors="replace")
            if done.returncode:
                raise SystemExit(f"The Rust session did not build here:\n{(done.stdout + done.stderr)[-3000:]}")
    return place


def built(root):
    """A test that skips without the Rust session never opens it, so its pass must not outlive this."""
    return (root / "experiments/rust_executor/target/release").is_dir()


def save(path, record, tries=3):
    """Windows refuses the swap while another program reads the file. The next save has it all."""
    temporary = path.with_suffix(f".{os.getpid()}")
    temporary.write_text(json.dumps(record), encoding="utf-8")
    for left in reversed(range(tries)):
        try:
            os.replace(temporary, path)
            return True
        except PermissionError:
            time.sleep(0.1 if left else 0)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("modules", nargs="*")
    parser.add_argument("--clone", action="store_true", help="test a private copy of HEAD")
    parser.add_argument("--fresh", action="store_true", help="reuse no earlier pass")
    parser.add_argument("--workers", type=int, default=min(10, max(1, (os.cpu_count() or 2) // 2)))
    parser.add_argument("--no-memo", action="store_true", help="recompute every matcher shape")
    parser.add_argument("--keep-going", action="store_true", help="do not stop after 5 failing parts")
    parser.add_argument("--write", type=Path, help="save the summary as JSON")
    parser.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        names, memo, out = args.worker
        worker(names.split(","), memo, out)
    began = time.perf_counter()
    kept = store()
    root = private_clone() if args.clone else ROOT
    note = "off" if args.no_memo else prepare_memo(root)
    print(f"matcher: {note}; {time.perf_counter() - began:.0f} s", flush=True)
    memo = "" if args.no_memo else str(memo_file(root))

    record_path = kept / "passes.json"
    record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}
    files = tree(root)
    head = git("rev-parse", "HEAD", root=root).strip()
    whole_key, names_key = digest([files, head]), digest([sorted(files), built(root)])
    modules = args.modules or sorted(p.stem for p in (root / "tests").glob("test_*.py"))
    cost = {}
    for name, row in record.items():
        cost[name.split(".")[0]] = cost.get(name.split(".")[0], 0) + row["seconds"]
    units = [u for m in modules for u in (parts(m, cost.get(m, 0)) if "." not in m else [m])]
    reused = [] if args.fresh else [u for u in units if reusable(record.get(u), files, whole_key, names_key)]
    left = [u for u in units if u not in set(reused)]
    # Failures first, then the longest, so a miss shows early and the end is short.
    left.sort(key=lambda u: (record.get(u, {}).get("ok", True),
                             -record.get(u, {}).get("seconds", 999 if u.split(".")[0] in BY_TEST else 30)))
    print(f"{len(units)} parts; {len(reused)} already passed; {len(left)} to run on {args.workers} workers", flush=True)
    logs = Path(tempfile.mkdtemp(prefix="check-"))
    lock, stop, rows = threading.Lock(), threading.Event(), {}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1", "OMP_NUM_THREADS": "2"}

    def run(index, unit):
        with gate:  # one start at a time, so each sees what the last one took
            while free_gib() < 2.5 and running and not stop.is_set():
                time.sleep(1)
            time.sleep(0.3)
        if stop.is_set():
            return
        running.add(unit)
        out = logs / f"{index}.json"
        start = time.perf_counter()
        done = subprocess.run([sys.executable, "-B", "-X", "faulthandler", str(root / "tests/check.py"), "--worker", unit, memo, str(out)],
                              cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace")
        running.discard(unit)
        got = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {
            "ran": 0, "asked": 0, "module_total": 0, "skipped": 0, "never_started": 0, "failures": 0, "errors": 1,
            "files": [], "whole": ["crashed"], "crashed": True}
        ok = done.returncode == 0 and got["ran"] + got["never_started"] == got["asked"]
        if got.get("crashed") and unit not in crashed and not stop.is_set():
            crashed[unit] = done.returncode
            (logs / f"{unit}.crash.log").write_text(done.stdout + done.stderr, encoding="utf-8")
            print(f"CRASHED {unit}, exit {done.returncode}. It runs again alone at the end.", flush=True)
            return
        loose = [n for n in got["files"] if n not in files and not n.startswith((".git/", "data_sources/archives/"))
                 and "__pycache__" not in n and (root / n).is_file()]
        if loose:  # neither committed nor a pinned archive
            got["whole"] = [*got["whole"], f"opens {loose[0]}"]
        got |= {"ok": ok, "exit": done.returncode, "seconds": round(time.perf_counter() - start, 1), "tree": whole_key,
                "names": names_key, "python": sys.version,
                "files": {name: files[name] for name in got["files"] if name in files}}
        with lock:
            rows[unit] = got
            record[unit] = got
            if not ok:
                log = logs / f"{unit}.log"
                log.write_text(done.stdout + done.stderr, encoding="utf-8")
                print(f"FAILED {unit} ({got['seconds']} s): {log}", flush=True)
                if sum(not r["ok"] for r in rows.values()) >= 5 and not args.keep_going:
                    stop.set()
            save(record_path, record)

    running, crashed, gate = set(), {}, threading.Lock()
    with futures.ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(run, range(len(left)), left))
    for number, unit in enumerate(list(crashed)):
        run(len(left) + number, unit)
    save(record_path, record, tries=50)

    everything = {**{u: record[u] for u in reused}, **rows}
    # Splitting must lose nothing: the parts of a module add up to the module.
    lost = []
    for module in {u.split(".")[0] for u in everything}:
        mine = [r for u, r in everything.items() if u.split(".")[0] == module]
        if module in modules and all(r["ok"] for r in mine) and sum(r["asked"] for r in mine) != mine[0]["module_total"]:
            lost.append(module)
    dirty = args.clone and git("status", "--porcelain", root=root).strip()
    total = {k: sum(r[k] for r in everything.values()) for k in ("ran", "never_started", "skipped", "failures", "errors")}
    failed = sorted(u for u, r in everything.items() if not r["ok"])
    ok = not failed and not lost and not dirty and len(everything) == len(units)
    summary = {"ok": ok, "head": head, "parts": len(units), "reused": len(reused), **total,
               "failed": failed, "crashed_first": crashed, "lost_tests": lost, "changed_copy": bool(dirty),
               "not_run": len(units) - len(everything), "seconds": round(time.perf_counter() - began, 1),
               "slowest": sorted(((r["seconds"], u) for u, r in rows.items()), reverse=True)[:12]}
    print(json.dumps(summary, indent=1))
    if args.write:
        args.write.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    raise SystemExit(not ok)


if __name__ == "__main__":
    main()
