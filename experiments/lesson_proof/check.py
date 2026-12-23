"""Reproduce the isolated lesson adjudicator proofs from trusted local tools."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


HERE = Path(__file__).resolve().parent
LEAN = "leanprover/lean4:v4.32.2"
PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
ANTT_BINARIES = {
    "antt": "c6589b304d15906b46a47876d9ff32e37eb9b4ef47d43cc50dcbdacca348f410",
    "antt-core": "d1f9cf8e75dc822ddcbe439f522ae1d6f3ca554628aa0892aa0285c2f53493e1",
}
THEOREMS = (
    "tentativeKeeps", "disputeKeeps", "clarificationKeeps",
    "conditionalKeeps", "assertionWrites",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mutate(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a single occurrence of {old}")
    return source.replace(old, new)


def run(args, work, *, env=None, expected=0):
    started = time.perf_counter()
    proc = subprocess.run(
        args, cwd=work, env=env, text=True, encoding="utf-8",
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
    )
    output = proc.stdout.replace(str(work), "<work>")
    if proc.returncode != expected:
        raise RuntimeError(f"Expected {expected}, got {proc.returncode}\n{output}")
    return {"ms": round((time.perf_counter() - started) * 1000, 3),
            "exit_code": proc.returncode, "output": output}


def check_lean():
    source = (HERE / "RateTransfer.lean").read_text(encoding="utf-8")
    bad = mutate(source, "answer * divisor = amount * rate := by",
                 "answer * divisor = divisor * rate := by")
    with tempfile.TemporaryDirectory(prefix="lesson-lean-") as folder:
        work = Path(folder)
        entry = work / "RateTransfer.lean"
        version = run(["lean", "+" + LEAN, "--version"], work)["output"].strip()
        entry.write_text(source, encoding="utf-8")
        accepted = run(["lean", "+" + LEAN, entry], work)
        axiom_lines = accepted["output"].splitlines()
        if len(axiom_lines) != 9 or any(
            not line.endswith(("does not depend on any axioms", "axioms: [propext]"))
            for line in axiom_lines
        ):
            raise ValueError(f"Unexpected Lean axiom report\n{accepted['output']}")
        entry.write_text(bad, encoding="utf-8")
        refusal = run(["lean", "+" + LEAN, entry], work, expected=1)
        if "type mismatch" not in refusal["output"].lower():
            raise RuntimeError(refusal["output"])
    return {
        "version": version, "source_sha256": digest(source.encode()),
        "wrong_transfer_sha256": digest(bad.encode()),
        "accepted": accepted, "wrong_transfer": refusal,
    }


def check_assignment():
    source = (HERE / "GeneralizedMixed.lean").read_text(encoding="utf-8")
    bad = mutate(source, "calculate r p b, calculate r q a", "calculate r p a, calculate r q b")
    with tempfile.TemporaryDirectory(prefix="assignment-lean-") as folder:
        work = Path(folder)
        entry = work / "GeneralizedMixed.lean"
        version = run(["lean", "+" + LEAN, "--version"], work)["output"].strip()
        entry.write_text(source, encoding="utf-8")
        accepted = run(["lean", "+" + LEAN, entry], work)
        statements = accepted["output"].splitlines()
        if len(set(statements)) != 14 or not all(
                line.endswith("does not depend on any axioms") for line in statements):
            raise ValueError("Unexpected assignment axioms")
        entry.write_text(bad, encoding="utf-8")
        refusal = run(["lean", "+" + LEAN, entry], work, expected=1)
        if "error:" not in refusal["output"]:
            raise ValueError("No failed proof for broken permutation")
    return dict(version=version, source_sha256=digest(source.encode()), accepted=accepted,
                wrong_permutation_sha256=digest(bad.encode()), wrong_permutation=refusal)


def check_antt(root, assignment=False):
    root = root.resolve()
    pin = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if pin != PIN:
        raise ValueError(f"Expected {PIN}, saw {pin}")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "."],
                   cwd=root, check=True)
    tools = root / "target/release"
    hashes = {name: digest((tools / name).read_bytes()) for name in ANTT_BINARIES}
    if hashes != ANTT_BINARIES:
        raise ValueError(f"Unexpected prebuilt binary digests: {hashes}")
    source = (HERE / ("Assignment.antt" if assignment else "Lib.antt")).read_text(encoding="utf-8")
    statements = ("firstReversal", "secondReversal", "orderedSecondLocal", "swappedFirstLocal",
                  "orderedFirstLocal", "swappedSecondLocal") if assignment else THEOREMS
    mutations = {
        "no_swap": mutate(source, "first swapped a b = b", "first swapped a b = a")
    } if assignment else {
        "tentative_writes": mutate(source, "nextFact old (tentative p) = old",
                                   "nextFact old (tentative p) = p"),
        "conditional_writes": mutate(source, "nextFact old (conditionalAnswer premise p) = old",
                                     "nextFact old (conditionalAnswer premise p) = p"),
    }
    with tempfile.TemporaryDirectory(prefix="lesson-antt-") as folder:
        work = Path(folder)
        (work / "src").mkdir()
        entry = work / "src/Lib.antt"
        project = {"name": "lesson", "mounts": {"std": str(root / "lib")}}
        (work / "antt-project.json").write_text(json.dumps(project), encoding="utf-8")
        env = dict(os.environ, ANTT_CACHE_DIR=str(work / "valid"))
        (work / "valid").mkdir()
        check = [tools / "antt", "check", "-j", "6", "src"]
        entry.write_text(source, encoding="utf-8")
        accepted = run(check, work, env=env)
        names = [f"lesson.{name}" for name in statements]
        reveal = [arg for name in names for arg in ("--show", name)]
        core = run([tools / "antt-core", "-j", "6", "--kernel", "proved",
                    *reveal, work / "valid"], work, env=env)
        printed = core["output"]
        if (any(f'"{name}" :' not in printed for name in names)
                or printed.count("axioms: none") != len(names)
                or "native extensions enabled: none" not in printed
                or not printed.startswith("kernel: proved")
                or not printed.rstrip().endswith("passed")):
            raise ValueError(f"Missing proof kernel evidence\n{printed}")
        refusals = {}
        expected = {"no_swap": "firstReversal", "tentative_writes": "tentativeKeeps",
                    "conditional_writes": "conditionalKeeps"}
        for key, corrupted in mutations.items():
            entry.write_text(corrupted, encoding="utf-8")
            cache = work / key
            cache.mkdir()
            env["ANTT_CACHE_DIR"] = str(cache)
            refusal = run(check, work, env=env, expected=1)
            if f"TypeMismatch: in `{expected[key]}`" not in refusal["output"]:
                raise ValueError(refusal["output"])
            refusals[key] = refusal
    return {
        "revision": PIN, "binaries": hashes, "source_sha256": digest(source.encode()),
        "mutation_sha256": {k: digest(v.encode()) for k, v in mutations.items()},
        "accepted": accepted, "proved_kernel": core, "refusals": refusals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=("lean", "antt"))
    parser.add_argument("--antt-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--assignment", action="store_true")
    args = parser.parse_args()
    if args.backend == "antt" and args.antt_root is None:
        parser.error("--antt-root is required for AnTT")
    if args.backend == "lean":
        result = check_assignment() if args.assignment else check_lean()
    else:
        result = check_antt(args.antt_root, args.assignment)
    document = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output is not None:
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            out.write(document)
    print(document, end="")


if __name__ == "__main__":
    main()
