"""Opt-in differential replay of the real validator, with local-only reuse."""
from collections import Counter
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO, StringIO, TextIOWrapper
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
import jsonschema


def runtime_root():
    # The external native WRITE driver may have selected a historical checkout.
    loaded = sys.modules.get("write_stage")
    return Path(loaded.__file__).resolve().parents[1] if loaded else ROOT


RUNTIME_ROOT = runtime_root()
with patch.object(sys, "path", [str(RUNTIME_ROOT / "scripts"), *sys.path]):
    import decompose
    import external_verifier
    import proof_artifacts
    import validate_nodes as validator
    import write_stage as writer

for module in (decompose, external_verifier, proof_artifacts, validator, writer):
    if Path(module.__file__).resolve().parent != RUNTIME_ROOT / "scripts":
        raise RuntimeError("Validator imports came from different checkouts")


SCHEMA = "schema/equation-node.schema.json"
GLOBAL_CHECKS = (
    (validator, "ingested_verdict_rule_errors"),
    (validator, "inferential_link_errors"),
    (validator, "scope_errors"),
    (validator, "verified_by_errors"),
    (external_verifier, "verdict_ledger_errors"),
)
LOCAL_CHECKS = ("minimal_schema_errors", "jsonschema_errors")
RUN = subprocess.run


@dataclass(frozen=True)
class Result:
    returncode: int
    stdout: str
    stderr: str


def arguments(root, data_dir, schema):
    return [str(root / "scripts/validate_nodes.py"), "--data-dir", str(data_dir),
            "--schema", str(schema)]


def cold(root, data_dir, schema, cwd):
    start = perf_counter()
    completed = RUN([sys.executable, *arguments(root, data_dir, schema)],
                    cwd=cwd, env=writer._subprocess_env(), capture_output=True,
                    encoding="utf-8", timeout=120)
    return Result(completed.returncode, completed.stdout, completed.stderr), {
        "seconds": perf_counter() - start,
    }


def script_snapshot(root):
    return {path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
            for path in sorted((root / "scripts").rglob("*.py"))}


IMPORTED_SOURCES = script_snapshot(RUNTIME_ROOT)


def local_schema(schema):
    """Internal references only. The fixed worker has no remote schema registry."""
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key in ("$ref", "$dynamicRef") and (
                    not isinstance(value, str) or not value.startswith("#")):
                return False
            if not local_schema(value):
                return False
    elif isinstance(schema, list):
        return all(map(local_schema, schema))
    return True


@dataclass(frozen=True)
class Entry:
    raw: bytes
    minimal: tuple[str, ...]
    jsonschema: tuple[str, ...]


class Worker:
    """One fixed interpreter, no concurrent validation or mutable parsed cache."""
    def __init__(self, guarded, *, verify=False):
        self.guarded = guarded
        self.verify = verify
        self.source = IMPORTED_SOURCES
        self.schema_raw = None
        self.previous = {}
        self.bindings = self.runtime()
        self.metrics = {}
        self.samples = []
        self.load = validator.load_json
        self.local = {name: getattr(validator, name) for name in LOCAL_CHECKS}

    @staticmethod
    def runtime():
        schema_validator = jsonschema.Draft202012Validator
        registered = tuple(sorted(schema_validator.VALIDATORS.items()))
        functions = (validator.main, validator.load_json,
                     *(getattr(validator, name) for name in LOCAL_CHECKS),
                     *(getattr(owner, name) for owner, name in GLOBAL_CHECKS),
                     json.loads, schema_validator, schema_validator.iter_errors,
                     *(fn for _, fn in registered))
        return (sys.getrecursionlimit(), sys.get_int_max_str_digits(),
                sys.modules.get("jsonschema"), schema_validator.TYPE_CHECKER,
                tuple(name for name, _ in registered),
                *((fn, getattr(fn, "__code__", None)) for fn in functions))

    def _timed(self, name, fn, *args):
        start = perf_counter()
        self.calls[name] += 1
        try:
            return fn(*args)
        finally:
            self.times[name] += perf_counter() - start

    def _read(self, path):
        if not self.guarded:
            return self._timed("read_parse", self.load, path)
        raw = self._timed("read", path.read_bytes)
        # The CLI decodes as UTF-8 with universal newline translation.
        def parse():
            with TextIOWrapper(BytesIO(raw), encoding="utf-8") as stream:
                return json.loads(stream.read())
        value = self._timed("parse", parse)
        if path == self.schema:
            if raw != self.schema_raw:
                self.previous.clear()
                self.schema_raw = raw
            self.schema_value = value
            self.reusable = local_schema(value)
            if not self.reusable:
                self.previous.clear()
        else:
            nodes = value.get("statement_nodes") if isinstance(value, dict) else None
            key = path.relative_to(self.data_dir).as_posix()
            self.pending = key, raw, nodes
        return value

    def _schema_check(self, name, schema, nodes):
        if not self.guarded:
            return self._timed(name, self.local[name], schema, nodes)
        key, raw, actual = self.pending
        if actual is not nodes or schema is not self.schema_value:
            raise ValueError("Unexpected validator local-check inputs")
        if name == LOCAL_CHECKS[0]:
            self.hit = self.previous.get(key) if self.reusable else None
            if self.hit is not None and self.hit.raw != raw:
                self.hit = None
            self.calls["hits" if self.hit else "misses"] += 1
        if self.hit:
            self.calls[name + "_reused"] += 1
            result = list(self.hit.minimal if name == LOCAL_CHECKS[0] else self.hit.jsonschema)
        else:
            result = self._timed(name, self.local[name], schema, nodes)
        if name == LOCAL_CHECKS[0]:
            self.minimal = tuple(result)
        elif self.reusable:
            self.current[key] = Entry(raw, self.minimal, tuple(result))
        return result

    def clear(self):
        self.previous.clear()
        self.schema_raw = None

    def _fallback(self, root, data_dir, schema, cwd, reason, start):
        self.clear()
        result, sample = cold(root, data_dir, schema, cwd)
        return result, {"seconds": perf_counter() - start, "fallback": reason,
                        "fallback_seconds": sample["seconds"], "calls": dict(self.calls),
                        "phases": dict(self.times), "global_order": self.global_order}

    def run(self, root, data_dir=None, schema=None, cwd=None):
        root = Path(root).resolve()
        self.data_dir = Path(data_dir or root / "data").resolve()
        self.schema = Path(schema or root / SCHEMA).resolve()
        cwd = Path(cwd or root).resolve()
        start = perf_counter()
        self.calls, self.times = Counter(), Counter()
        self.global_order = []
        self.current = {}
        self.pending = None
        self.hit = None
        self.schema_value = None
        out, err = StringIO(), StringIO()
        fallback = None
        try:
            source = self._timed("source_guard", script_snapshot, root)
            runtime_source = self._timed("runtime_source_guard", script_snapshot, RUNTIME_ROOT)
            if source != self.source or runtime_source != self.source or self.runtime() != self.bindings:
                fallback = "trusted implementation changed"
                raise ValueError(fallback)
            old_cwd = Path.cwd()
            with ExitStack() as stack:
                stack.callback(os.chdir, old_cwd)
                os.chdir(cwd)
                stack.enter_context(patch.object(sys, "argv", arguments(root, self.data_dir, self.schema)))
                stack.enter_context(patch.object(validator, "REPO_ROOT", root))
                stack.enter_context(patch.object(validator, "load_json", self._read))
                for name in LOCAL_CHECKS:
                    def local(schema, nodes, name=name):
                        return self._schema_check(name, schema, nodes)
                    stack.enter_context(patch.object(validator, name, local))
                for owner, name in GLOBAL_CHECKS:
                    def global_check(*args, name=name, fn=getattr(owner, name)):
                        self.global_order.append(name)
                        return self._timed(name, fn, *args)
                    stack.enter_context(patch.object(owner, name, global_check))
                stack.enter_context(redirect_stdout(out))
                stack.enter_context(redirect_stderr(err))
                code = validator.main()
            self.previous = self.current
            result = Result(code, out.getvalue(), err.getvalue())
            return result, {"seconds": perf_counter() - start,
                            "calls": dict(self.calls), "phases": dict(self.times),
                            "global_order": self.global_order}
        except (Exception, SystemExit) as exc:
            # The original process supplies its own exact traceback and exit code.
            return self._fallback(root, self.data_dir, self.schema, cwd,
                                  fallback or type(exc).__name__, start)
        finally:
            self.current = {}
            self.pending = self.hit = self.schema_value = None

    def validate_data(self, data_dir, repo_root, cwd, scrub):
        """Opt-in adapter for absolute paths in this isolated, serial study."""
        result, self.metrics = self.run(repo_root, data_dir=data_dir, cwd=cwd)
        self.metrics.update(status=result.returncode,
                            stdout_sha256=sha256(result.stdout.encode()).hexdigest(),
                            stderr_sha256=sha256(result.stderr.encode()).hexdigest())
        if self.verify:
            reference, cost = cold(repo_root, data_dir, repo_root / SCHEMA, cwd)
            if reference != result:
                raise ValueError("Different validation status or complete diagnostics")
            self.metrics["matched_seconds"] = cost["seconds"]
        self.samples.append(self.metrics)
        if result.returncode:
            raise writer.Refusal("schema_and_link_validation", writer._scrub(
                (result.stdout + result.stderr).strip()[-800:], scrub))
        return writer._scrub(result.stdout.strip().splitlines()[-1], scrub)


def compare(root, workers, expected_code, expected_hits, label, needle=None):
    reference, measured = cold(root, root / "data", root / SCHEMA, root)
    rows = {"ordinary": measured}
    if reference.returncode != expected_code or (needle and needle not in reference.stdout + reference.stderr):
        raise ValueError((label, reference))
    for mode, worker in workers.items():
        result, sample = worker.run(root)
        if result != reference:
            raise ValueError((label, mode, reference, result))
        if ("fallback" not in sample and
                (sample["global_order"] != [name for _, name in GLOBAL_CHECKS]
                 or any(sample["calls"].get(name) != 1 for _, name in GLOBAL_CHECKS))):
            raise ValueError((label, mode, "Missing fresh global check", sample))
        rows[mode] = sample
    sample = rows["guarded"]
    if expected_hits is None:
        if "fallback" not in sample:
            raise ValueError((label, "Expected fallback", sample))
    elif "fallback" in sample or sample["calls"].get("hits", 0) != expected_hits:
        raise ValueError((label, "Unexpected guarded hits", sample))
    return {"case": label, "result": asdict(reference), "arms": rows}


def corpus_copy(root):
    for name in ("scripts", "data", "schema", "prover"):
        shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns(*writer.SCRATCH_IGNORED))


def benchmark():
    with TemporaryDirectory(prefix="validation-trial-") as temporary:
        root = Path(temporary)
        corpus_copy(root)
        count = len(list((root / "data").glob("*/nodes.json")))
        workers = {"persistent": Worker(False), "guarded": Worker(True)}
        rows = []
        def trial(label, status, hits, needle=None):
            row = compare(root, workers, status, hits, label, needle)
            rows.append(row)
            print(label, {mode: round(sample["seconds"], 3) for mode, sample in row["arms"].items()},
                  file=sys.stderr, flush=True)
        trial("cold", 0, 0)
        trial("unchanged", 0, count)
        path = root / "data/algebra/nodes.json"
        original = path.read_bytes()
        stat = path.stat()
        invalid = original.replace(b'"epistemic_status": "formal"', b'"epistemic_status": "forged"', 1)
        if invalid == original or len(invalid) != len(original):
            raise ValueError("No same-size invalidation control")
        path.write_bytes(invalid)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        trial("same-size invalid edit", 1, count - 1, "invalid epistemic_status `forged`")
        # An input-oblivious positive answer would miss both original local diagnostics.
        if rows[1]["result"] == rows[-1]["result"]:
            raise ValueError("Content-blind control did not diverge")
        trial("unchanged invalid", 1, count, "invalid epistemic_status `forged`")
        path.write_bytes(original)
        trial("restore corpus", 0, count - 1)
        corpus = json.loads(original)
        corpus["statement_nodes"][0]["inferential_links"]["entails"] = ["missing.node"]
        path.write_text(json.dumps(corpus, ensure_ascii=False), encoding="utf-8")
        trial("dangling link", 1, count - 1, "references missing node `missing.node`")
        path.write_bytes(original)
        trial("restore link", 0, count - 1)
        manifest = json.loads((root / "prover/proof-artifact-manifest.json").read_bytes())
        artifact = root / next(iter(manifest["artifacts"]))
        artifact_before = artifact.read_bytes()
        artifact.write_bytes(artifact_before + b"\n")
        trial("changed proof pin", 1, count, "manifest pins")
        artifact.write_bytes(artifact_before)
        trial("restored proof pin", 0, count)
        path.unlink()
        trial("deleted corpus", 0, count - 1)
        path.write_bytes(original)
        trial("restored corpus path", 0, count - 1)
        schema = root / SCHEMA
        schema_before = schema.read_bytes()
        changed_schema = json.loads(schema_before)
        changed_schema["properties"]["title"]["not"] = {"const": "Quadratic Formula"}
        schema.write_text(json.dumps(changed_schema), encoding="utf-8")
        trial("changed schema", 1, 0, "Quadratic Formula")
        schema.write_bytes(schema_before)
        trial("restored schema", 0, 0)
        path.write_bytes(b"{broken")
        trial("malformed corpus", 1, None, "JSONDecodeError")
        path.write_bytes(original)
        trial("restored malformed corpus", 0, 0)
        script = root / "scripts/validate_nodes.py"
        script_before = script.read_bytes()
        script.write_bytes(script_before + b"\n# source invalidation control\n")
        trial("changed implementation", 0, None)
        script.write_bytes(script_before)
        trial("restored implementation", 0, 0)
        from experiments.release_shadow_replay import peak_mib
        return {"corpora": count, "source_files": len(workers["guarded"].source),
                "python": sys.version, "jsonschema": version("jsonschema"),
                "peak_worker_mib": peak_mib(),
                "rows": rows}


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2, ensure_ascii=False))
