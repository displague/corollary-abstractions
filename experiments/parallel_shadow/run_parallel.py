"""Opt-in isolated two-child WRITE shadow. Research only, never a release gate."""
from collections import Counter
from contextlib import ExitStack, redirect_stdout
from functools import partial
from hashlib import sha256
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter, process_time, sleep
import traceback
import unittest
from unittest.mock import patch

if __package__:
    from . import compare_parallel as compare
else:
    import compare_parallel as compare

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]
SOURCE_TIP = "910801eb357181cfc57529f045126bb7e0c5d5a9"


def req(condition, reason):
    compare.require(condition, reason)


def hash_file(path):
    h = sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def canonical(path):
    path = path.absolute()
    resolved = path.resolve(strict=True)
    req(path == resolved and not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
        f"Path must be canonical, without links: {path}")
    return resolved


def is_within(path, parent):
    return path == parent or parent in path.parents


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=root, env=env)


def checkout(root, tip, *, clone):
    root = canonical(root)
    req(git(root, "rev-parse", "HEAD").strip().decode() == tip, f"Wrong checkout: {root}")
    req(Path(git(root, "rev-parse", "--show-toplevel").strip().decode()).resolve() == root,
        f"Not a checkout root: {root}")
    args = ("status", "--porcelain", "--untracked-files=all" if clone else "--untracked-files=no")
    req(not git(root, *args), f"Dirty checkout: {root}")
    if clone:
        req(not git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z"), "Clone contains ignored working files")
        dotgit = canonical(root / ".git")
        req(dotgit.is_dir() and Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip().decode()).resolve() == dotgit,
            "Each child must have an independent clone and Git directory")
    return root


def tracked_manifest(root, prefix):
    hashes = {}
    for raw in git(root, "ls-files", "-z").split(b"\0"):
        if not raw:
            continue
        relative = raw.decode("utf-8")
        path = canonical(root / relative)
        req(is_within(path, root) and path.is_file(), f"Unexpected tracked path: {relative}")
        hashes[prefix + relative] = hash_file(path)
    req(hashes, f"No tracked files: {root}")
    return hashes


def git_identity(tree):
    exe = shutil.which("git")
    req(exe, "Missing Git")
    # Record only digests. Effective configuration may contain private settings.
    state = git(tree, "config", "--null", "--list", "--includes")
    return compare.canonical_hash([hash_file(Path(exe)), sha256(state).hexdigest()])


def dependency_identity():
    packages = sorted((d.metadata.get("Name", ""), d.version) for d in importlib.metadata.distributions())
    installed = {}
    for name in ("jsonschema", "jsonschema-specifications", "referencing", "attrs", "rpds-py", "typing-extensions"):
        try:
            dist = importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            if name == "typing-extensions":
                continue
            raise
        req(dist.files is not None, "Cannot pin installed validator dependency " + name)
        for item in dist.files:
            if "__pycache__" in item.parts or item.suffix in (".pyc", ".pyo"):
                continue
            path = Path(dist.locate_file(item)).resolve(strict=True)
            req(path.is_file(), "Dependency record is not a file")
            installed[name + "/" + item.as_posix()] = hash_file(path)
    return compare.canonical_hash({"python": sys.version, "platform": sys.platform,
                                   "implementation": sys.implementation.name, "packages": packages, "validator_files": installed})


def binary(source):
    return source / "experiments/rust_executor/target/release" / ("shape_search.exe" if os.name == "nt" else "shape_search")


def source_manifest(tree):
    source = checkout(SOURCE, SOURCE_TIP, clone=False)
    tree = checkout(tree, compare.TIP, clone=True)
    result = tracked_manifest(tree, "runtime/")
    result.update(tracked_manifest(source, "driver/"))
    result["binary"] = hash_file(canonical(binary(source)))
    result["interpreter"] = hash_file(canonical(Path(sys.executable)))
    result["dependencies"] = dependency_identity()
    result["git"] = git_identity(tree)
    result["base_interpreter"] = hash_file(Path(sys._base_executable).resolve(strict=True))
    for name in ("run_parallel.py", "compare_parallel.py"):
        result["adapter/" + name] = hash_file(HERE / name)
    return result


def validate_trees(trees):
    roots = [checkout(Path(x), compare.TIP, clone=True) for x in trees]
    req(len(set(roots)) == 2 and all(not is_within(a, b) for a, b in ((roots[0], roots[1]), (roots[1], roots[0]))),
        "Need two distinct non-nested clones")
    req(all(not is_within(root, SOURCE) and not is_within(SOURCE, root) for root in roots), "Driver overlaps clone")
    req(all(not is_within(root, HERE) and not is_within(HERE, root) for root in roots), "Private logs overlap clone")
    return roots


def read_refs(paths, pins):
    logs = []
    for path, pin in zip(paths, pins, strict=True):
        logs.append(compare.read_pinned(path, pin))
    ordinary, native, validated = logs
    compare.check_reference(ordinary)
    for record in (native, validated):
        compare.check_reference(record["actual"])
        req(record["baseline_sha256"] == pins[0], "Wrong ordinary baseline")
    for name in ("baseline_sha256", "binary_sha256", "native_calls", "calls", "above", "single"):
        req(native[name] == validated[name], "Historical native comparison drift: " + name)
    samples = validated["validation"]
    req(len(samples) == validated["calls"]["validation"] == 69, "Historical validation count")
    compare.check_validation_reference(samples)
    return logs


def load_named(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def full_reference_checks(order, native_driver, refs, source_pins):
    ordinary, native, validated = refs
    with patch.object(order.prior, "SETTINGS_TIP", compare.TIP):
        native_driver.check_against(order, ordinary, native["actual"])
        native_driver.check_against(order, ordinary, validated["actual"])
    req(native["binary_sha256"] == source_pins["binary"], "Native executable differs from serial reference")
    req(validated["validator_sha256"] == source_pins["driver/experiments/validation_trial.py"],
        "Validated source differs from matched reference")


def exercise(tree, index, refs, manifest, temp, metrics, paired):
    source = canonical(SOURCE)
    os.chdir(tree)
    sys.path[:1] = [str(tree), str(tree / "tests"), str(tree / "scripts"), str(source / "experiments")]
    from experiments import write_order_shadow as order
    import test_write_stage as fixture
    import write_stage as writer
    native_driver = load_named("native_write_trial", source / "experiments/native_write_trial.py")
    native = native_driver.native_module()
    validation = load_named("validation_trial", source / "experiments/validation_trial.py")
    req(Path(order.__file__).resolve() == tree / "experiments/write_order_shadow.py", "Wrong order hooks")
    req(Path(fixture.__file__).resolve() == tree / "tests/test_write_stage.py" and
        Path(writer.__file__).resolve() == tree / "scripts/write_stage.py" and
        validation.RUNTIME_ROOT == tree and validation.writer is writer and writer.match_signatures is native.match,
        "Mixed fixture, writer, validator, or matcher imports")
    full_reference_checks(order, native_driver, refs, manifest)
    reference = refs[0]
    assignments = compare.plan(reference)
    expected = assignments[index]
    clock = native_driver.Clock()
    worker = validation.Worker(True, verify=paired)
    samples = {name: [] for name in expected}
    capture = []
    guarded_capture = []
    original_cold = validation.cold
    original_run = worker.run

    def observed_cold(*args, **kwargs):
        result, cost = original_cold(*args, **kwargs)
        capture.append(dict(status=result.returncode,
                            stdout_sha256=sha256(result.stdout.encode()).hexdigest(),
                            stderr_sha256=sha256(result.stderr.encode()).hexdigest(),
                            stdout=result.stdout, stderr=result.stderr, seconds=cost["seconds"]))
        return result, cost

    def observed_run(*args, **kwargs):
        result, cost = original_run(*args, **kwargs)
        guarded_capture.append(dict(status=result.returncode,
                                    stdout_sha256=sha256(result.stdout.encode()).hexdigest(),
                                    stderr_sha256=sha256(result.stderr.encode()).hexdigest(),
                                    stdout=result.stdout, stderr=result.stderr))
        return result, cost

    # Track every attempt, even if the writer catches and refuses an error
    # raised before Worker.validate_data appends its comparison sample.
    def observed_validation(*args, **kwargs):
        name = hooks.current
        events = samples.setdefault(name, [])
        captured = len(capture)
        guarded_before = len(guarded_capture)
        before = len(worker.samples)
        item = dict(test=name, ordinal=len(events))
        events.append(item)
        try:
            return worker.validate_data(*args, **kwargs)
        except BaseException as exc:
            item["raised"] = type(exc).__name__
            raise
        finally:
            if len(worker.samples) == before + 1:
                item.update(worker.samples[-1])
            else:
                item["incomplete_sample"] = True
            fresh = capture[captured:]
            if paired and "fallback" in item and len(fresh) == 2:
                item["fallback_cold"], item["cold"] = fresh
            elif paired and "fallback" not in item and len(fresh) == 1:
                item["cold"] = fresh[0]
            elif not paired and "fallback" in item and len(fresh) == 1:
                item["fallback_cold"] = fresh[0]
            elif not paired and "fallback" not in item and not fresh:
                pass
            else:
                item["incomplete_cold"] = True
            if len(guarded_capture) == guarded_before + 1:
                item["guarded"] = guarded_capture[-1]
            else:
                item["incomplete_guarded"] = True

    class Observed(order.Observations):
        def __init__(self, batch):
            super().__init__(batch)
            self.parser.load = clock.wrap("load", self.parser.load)
            self.report = clock.wrap("report", self.report)

    with ExitStack() as stack:
        enter = stack.enter_context
        native_worker = enter(native.NativeSearch())
        enter(patch.object(native.match, "shape_resort", native_worker))
        enter(patch.object(validation, "cold", observed_cold))
        enter(patch.object(worker, "run", observed_run))
        enter(patch.object(writer, "_validate_data", observed_validation))
        # As in the existing driver, build the guarded parser only after
        # native substitution and instrument outer operations independently.
        batch = load_named("experiments.write_batch", tree / "experiments/write_batch.py")
        hooks = Observed(batch)
        req(batch.ROOT == tree and fixture.accept_write is writer.accept_write and
            batch.profile.writer is writer and batch.profile.matcher is native.match,
            "Mixed batch imports")
        for owner, name, label in (
            (fixture.MiniRepo, "__init__", "fixture"), (fixture.MiniRepo, "close", "fixture_cleanup"),
            (fixture, "working_tree_digest", "fixture_digest"), (writer, "working_tree_digest", "writer_digest"),
            (writer, "working_tree_file_digests", "files"), (writer, "_scratch_checkout", "scratch_copy"),
            (writer, "_validate_data", "validation"), (writer, "_corpus_snapshot", "snapshot"),
        ):
            enter(patch.object(owner, name, clock.wrap(label, getattr(owner, name))))
        cpu, start, first = process_time(), perf_counter(), batch.io_bytes()
        suite = unittest.defaultTestLoader.discover("tests", pattern="test_write_stage.py")
        tests = list(order.cases(suite))
        req([test.id() for test in tests] == reference["rows"], "Discovery drift")
        checkout(tree, compare.TIP, clone=True)
        selected = [test for test in tests if test.id() in set(expected)]
        req([test.id() for test in selected] == expected, "Wrong partition")
        receipt = partial(hooks.observe, writer._write_receipt_atomic, False)
        enter(patch.object(writer, "match_signatures", hooks))
        enter(patch.object(writer, "_measure_matcher_delta", hooks.measure_delta))
        enter(patch.object(writer, "_write_receipt_atomic", receipt))
        enter(patch.object(fixture, "patch", hooks.fixture_patch))
        # Keep any ordinary fixture print out of the JSON result.
        with redirect_stdout(sys.stderr):
            unittest.TestSuite(selected).run(hooks)
        seconds, cpu_seconds, last = perf_counter() - start, process_time() - cpu, batch.io_bytes()
        metrics.update(tip=compare.TIP, checkout_sha256=sha256(os.fsencode(tree)).hexdigest(),
                       temp_sha256=sha256(os.fsencode(temp)).hexdigest(),
                       tests=hooks.testsRun, successes=len(hooks.rows), skipped=len(hooks.skipped),
                       errors=len(hooks.errors), failures=len(hooks.failures),
                       expected_failures=len(hooks.expectedFailures), unexpected_successes=len(hooks.unexpectedSuccesses),
                       error_details=hooks.errors and [(str(t), msg) for t, msg in hooks.errors],
                       failure_details=hooks.failures and [(str(t), msg) for t, msg in hooks.failures],
                       rows=hooks.rows, execution_sha256=compare.digest(hooks.rows),
                       calls=dict(hooks.parser.calls), loads=hooks.loads, reports=hooks.reports, deltas=hooks.deltas,
                       trace=hooks.trace, report_hashes=hooks.report_hashes, receipts=hooks.receipts,
                       receipt_calls=sum(map(len, hooks.receipts.values())), validation=samples,
                       validation_calls=clock.calls["validation"], native_calls=native_worker.sent,
                       native_above=native_worker.above, native_single=native_worker.single,
                       profile_calls=dict(clock.calls), profile_ns=dict(clock.times), seconds=seconds,
                       cpu_seconds=cpu_seconds, peak_mib=batch.peak_mib(),
                       read_write_bytes=[b-a for a, b in zip(first, last)] if first else None)
    req(hooks.wasSuccessful() and not hooks.expectedFailures and not hooks.unexpectedSuccesses
        and hooks.rows == expected and list(hooks.trace) == expected, "Shard suite failed")
    req(hooks.pending is None and not clock.nested and native_worker.sent > 0
        and clock.calls["load"] == clock.calls["report"] == hooks.loads == hooks.reports
        and clock.calls["fixture"] == clock.calls["fixture_cleanup"] == len(expected), "Incomplete hook or fixture activity")
    fallbacks = sum("fallback" in sample for sample in worker.samples)
    req(set(samples) == set(expected) and len(worker.samples) == len(guarded_capture) == clock.calls["validation"]
        and len(capture) == (clock.calls["validation"] if paired else 0) + fallbacks,
        "Incomplete cold samples")
    for events in samples.values():
        for item in events:
            req("incomplete_sample" not in item and "incomplete_cold" not in item and
                "incomplete_guarded" not in item and
                ("matched_seconds" in item) == paired and ("fallback" not in item or item["fallback"] == compare.FALLBACK_REASON),
                "Validation escaped complete cold comparison")
    checkout(tree, compare.TIP, clone=True)


def child(config_path, config_pin, index, paired, paired_dir=None, paired_pin=None):
    global SOURCE
    data = compare.read_pinned(config_path, config_pin)
    SOURCE = canonical(Path(data["source"]))
    tree = Path(data["trees"][index])
    temp = canonical(config_path.parent / f"temp-{index}")
    req(tempfile.gettempdir() == str(temp), "Temp environment escaped shard")
    metrics = {"verdict": "failed", "shard": index, "paired": paired}
    try:
        # Parent releases the barrier only after the process has containment.
        barrier = config_path.parent / f"start-{index}"
        deadline = perf_counter() + 30
        while not barrier.exists():
            req(perf_counter() < deadline, "Parent containment barrier timed out")
            sleep(0.05)
        refs = read_refs(data["refs"], data["reference_pins"])
        if not paired:
            verify_prerequisite(paired_dir, paired_pin, data, refs)
        actual = source_manifest(tree)
        req(actual == data["manifest"], "Pre-run source mismatch")
        metrics["sources_before"] = actual
        exercise(tree, index, refs, actual, temp, metrics, paired)
        metrics["sources_after"] = source_manifest(tree)
        req(metrics["sources_after"] == actual, "Post-run source mismatch")
        req(not any(temp.iterdir()), "Temporary state leaked after shard")
        metrics["verdict"] = "passed"
    except BaseException:
        metrics["exception"] = traceback.format_exc()
    print(json.dumps(metrics, indent=2, allow_nan=False), flush=True)
    return int(metrics["verdict"] != "passed")


def validate_refs_manifest(refs, manifest):
    ordinary, native, validated = refs
    req(native["binary_sha256"] == manifest["binary"], "Native executable differs from serial reference")
    req(validated["validator_sha256"] == manifest["driver/experiments/validation_trial.py"], "Validator source differs from serial reference")
    for record in (native["actual"], validated["actual"]):
        req(record["rows"] == ordinary["rows"] and record["trace"] == ordinary["trace"] and
            record["report_hashes"] == ordinary["report_hashes"], "Historical reference evidence differs")


def prepare(args):
    global SOURCE
    SOURCE = canonical(args.source)
    trees = validate_trees(args.trees)
    refs = [str(canonical(Path(p))) for p in args.references]
    pins = args.reference_sha256
    req(all(compare.valid_hash(pin) for pin in pins), "Supply the three retained SHA-256 pins")
    logs = read_refs(refs, pins)
    manifest = source_manifest(trees[0])
    req(source_manifest(trees[1]) == manifest, "Different clone contents")
    validate_refs_manifest(logs, manifest)
    return dict(source=str(SOURCE), trees=list(map(str, trees)), refs=refs, reference_pins=pins, manifest=manifest)


class Containment:
    """Windows Job Object kills descendants; POSIX uses a fresh process group."""
    def __init__(self):
        self.processes = []
        self.jobs = []

    def __enter__(self):
        return self

    def attach(self, proc):
        self.processes.append(proc)
        if os.name != "nt":
            return
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        kernel.SetInformationJobObject.restype = wintypes.BOOL
        kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        kernel.AssignProcessToJobObject.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]
        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", ctypes.c_ulonglong * 6),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        job = kernel.CreateJobObjectW(None, None)
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
        self.jobs.append((kernel, job))
        info = Extended()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not kernel.AssignProcessToJobObject(job, wintypes.HANDLE(int(proc._handle))):
            raise ctypes.WinError(ctypes.get_last_error())

    def __exit__(self, *exc):
        for kernel, job in self.jobs:
            kernel.CloseHandle(job)
        for proc in self.processes:
            if os.name == "nt":
                if proc.poll() is None:
                    proc.kill()
            else:
                # The leader can exit while a worker remains in its process group.
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            proc.wait(timeout=15)


def child_env(temp):
    env = dict(os.environ)
    for key in list(env):
        if key.upper().startswith(("GIT_", "PYTHON")):
            del env[key]
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), PYTHONDONTWRITEBYTECODE="1",
               PYTHONIOENCODING="utf-8")
    return env


def verify_prerequisite(directory, pin, data, logs):
    req(directory is not None and compare.valid_hash(pin), "Missing pinned paired prerequisite")
    directory = canonical(directory)
    summary = compare.read_pinned(directory / "comparison.json", pin)
    req(summary["verdict"] == "offline evidence comparison passed" and summary["paired"] is True
        and summary["release_eligibility"] is False and not summary["historical_profile_differences"]
        and not summary["historical_validation_differences"], "Paired prerequisite did not pass")
    config = json.loads((directory / "config.json").read_bytes())
    req(config["manifest"] == data["manifest"] and config["reference_pins"] == data["reference_pins"],
        "Paired prerequisite used different source or reference pins")
    req(len(summary["log_sha256"]) == 2, "Paired child roster")
    shards = [compare.read_pinned(directory / f"child-{i}.json", digest)
              for i, digest in enumerate(summary["log_sha256"])]
    req(all(shard["paired"] is True for shard in shards), "Prerequisite child mode")
    result = compare.compare(logs[0], shards, data["manifest"], logs[2]["validation"], paired=True)
    req(all(summary[key] == value for key, value in result.items()), "Paired summary differs from reconstructed evidence")
    profile = Counter()
    for shard in shards:
        profile.update(shard["profile_calls"])
    req(dict(profile) == summary["profile_calls"] == logs[2]["calls"], "Paired profiling differs")
    return shards


def check_guarded_previous(shards, previous):
    for current, paired in zip(shards, previous, strict=True):
        req(current["paired"] is False and current["rows"] == paired["rows"], "Guarded child roster differs")
        for name in current["rows"]:
            for first, second in zip(current["validation"][name], paired["validation"][name], strict=True):
                fields = ("test", "ordinal", "status", "stdout_sha256", "stderr_sha256", "global_order", "guarded")
                req(all(first[key] == second[key] for key in fields) and first.get("fallback") == second.get("fallback"),
                    "Guarded sample differs from paired prerequisite")


def run(config_path, config_pin, directory, timeout, paired_dir=None, paired_pin=None):
    global SOURCE
    entered = perf_counter()
    req(0 < timeout <= 7200, "Invalid timeout")
    data = compare.read_pinned(config_path, config_pin)
    SOURCE = canonical(Path(data["source"]))
    trees = validate_trees(data["trees"])
    logs = read_refs(data["refs"], data["reference_pins"])
    req(all(source_manifest(tree) == data["manifest"] for tree in trees), "Stale source manifest")
    validate_refs_manifest(logs, data["manifest"])
    paired = paired_dir is None
    previous = None if paired else verify_prerequisite(paired_dir, paired_pin, data, logs)
    directory = directory.absolute()
    req(directory.parent.resolve(strict=True) == directory.parent and not directory.exists() and not directory.is_symlink()
        and all(not is_within(directory, root) and not is_within(root, directory) for root in [SOURCE, *trees]),
        "Use a fresh run directory outside driver and runtime checkouts")
    directory.mkdir()
    config = directory / "config.json"
    config.write_bytes(config_path.read_bytes())
    req(hash_file(config) == config_pin, "Config changed during copy")
    started = perf_counter()
    with ExitStack() as stack:
        containment = stack.enter_context(Containment())
        procs = []
        for index, tree in enumerate(trees):
            temp = directory / f"temp-{index}"
            temp.mkdir()
            out = stack.enter_context((directory / f"child-{index}.json").open("xb"))
            err = stack.enter_context((directory / f"child-{index}.stderr").open("xb"))
            command = [sys.executable, "-B", "-X", "utf8", str(HERE / "run_parallel.py"),
                       "child", str(config), config_pin, str(index), "paired" if paired else "guarded"]
            if not paired:
                command.extend([str(paired_dir.resolve()), paired_pin])
            proc = subprocess.Popen(command, cwd=tree, env=child_env(temp), stdout=out, stderr=err,
                                    start_new_session=os.name != "nt")
            containment.attach(proc)
            procs.append(proc)
        # Release both only after both subprocess trees are contained.
        for index in range(2):
            (directory / f"start-{index}").touch(exist_ok=False)
        while True:
            statuses = [proc.poll() for proc in procs]
            req(not any(code not in (None, 0) for code in statuses), f"Child failed: {statuses}")
            if statuses == [0, 0]:
                break
            req(perf_counter() - started < timeout, "Two-worker shadow timed out")
            sleep(0.1)
        elapsed = perf_counter() - started
    shards = [json.loads((directory / f"child-{i}.json").read_bytes()) for i in range(2)]
    result = compare.compare(logs[0], shards, data["manifest"], logs[2]["validation"], paired=paired)
    if previous is not None:
        check_guarded_previous(shards, previous)
        result["paired_prerequisite_sha256"] = paired_pin
    result.update(wall_seconds=elapsed, child_cpu_seconds=sum(s["cpu_seconds"] for s in shards),
                  individual_peak_mib=[s["peak_mib"] for s in shards],
                  child_logical_io=[s["read_write_bytes"] for s in shards],
                  log_sha256=[hash_file(directory / f"child-{i}.json") for i in range(2)])
    measured_profile = Counter()
    for shard in shards:
        measured_profile.update(shard["profile_calls"])
    result["profile_calls"] = dict(measured_profile)
    result["historical_profile_differences"] = {
        name: [logs[2]["calls"].get(name, 0), measured_profile[name]]
        for name in sorted(set(logs[2]["calls"]) | set(measured_profile))
        if logs[2]["calls"].get(name, 0) != measured_profile[name]
    }
    historical = logs[2]["validation"]
    found = {name: group for shard in shards for name, group in shard["validation"].items()}
    actual = [sample for name in logs[0]["rows"] for sample in found[name]]
    fields = ("status", "stdout_sha256", "stderr_sha256")
    result["historical_validation_differences"] = [i for i, (a, b) in enumerate(zip(historical, actual, strict=True))
                                                     if any(a[k] != b[k] for k in fields)]
    if result["historical_validation_differences"] or result["historical_profile_differences"]:
        result["verdict"] = "requires inspection of historical validation or call differences"
    result["run_through_comparison_seconds"] = perf_counter() - entered
    (directory / "comparison.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(result, indent=2, allow_nan=False))
    return int(bool(result["historical_validation_differences"] or result["historical_profile_differences"]))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    prepare_parser = sub.add_parser("prepare", help="read-only pin generation; review output first")
    prepare_parser.add_argument("--source", type=Path, default=SOURCE)
    prepare_parser.add_argument("--trees", type=Path, nargs=2, required=True)
    prepare_parser.add_argument("--references", type=Path, nargs=3, required=True,
                                metavar=("ORDINARY", "NATIVE", "VALIDATED"))
    prepare_parser.add_argument("--reference-sha256", nargs=3, required=True,
                                metavar=("ORDINARY", "NATIVE", "VALIDATED"))
    run_parser = sub.add_parser("run", help="execute both isolated children")
    run_parser.add_argument("config", type=Path)
    run_parser.add_argument("config_sha256")
    run_parser.add_argument("directory", type=Path)
    run_parser.add_argument("--timeout", type=int, default=2400)
    run_parser.add_argument("--guarded-only", type=Path)
    run_parser.add_argument("--paired-comparison-sha256")
    child_parser = sub.add_parser("child", help=argparse.SUPPRESS)
    child_parser.add_argument("config", type=Path)
    child_parser.add_argument("config_sha256")
    child_parser.add_argument("index", type=int, choices=(0, 1))
    child_parser.add_argument("validation_mode", choices=("paired", "guarded"))
    child_parser.add_argument("paired_dir", type=Path, nargs="?")
    child_parser.add_argument("paired_pin", nargs="?")
    args = parser.parse_args()
    req(not sys.flags.optimize and sys.dont_write_bytecode, "Use Python -B, without -O")
    if args.mode == "prepare":
        print(json.dumps(prepare(args), indent=2, sort_keys=True))
        return 0
    if args.mode == "child":
        return child(args.config, args.config_sha256, args.index, args.validation_mode == "paired", args.paired_dir, args.paired_pin)
    req((args.guarded_only is None) == (args.paired_comparison_sha256 is None), "Guarded-only requires paired directory and comparison hash")
    return run(args.config, args.config_sha256, args.directory, args.timeout, args.guarded_only, args.paired_comparison_sha256)


if __name__ == "__main__":
    sys.exit(main())
