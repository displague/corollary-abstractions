"""Offline v0.26 release experiment. No policy decisions or pass reuse."""

from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TIPS = (
    "476670d3a5745b1af1f17d5029aa61cb554ee82c",
    "f3b13e4382b405ffc12dbb79ba14c9380b8b0c83",
    "03f4ef0f2a555053e352420d708a0c9227f7606d",
)

# Preserve the WordNet -> Git interaction even under parallel execution.
CHECKS = (
    "test_algorithms_ingest",
    "test_gloss",
    "test_measurement_tools.TimingToolTests",
    "test_onestep_census.TheFloorReadoutClaimsOnlyWhatItMeasured.test_the_slice_did_not_seal_q60",
    "test_retraction_closure.GroundTruthIsCommitted.test_every_quote_is_a_substring_of_its_file_as_audited",
    "test_when_to_ask_prereg.RegisteredConstruction.test_existing_manifest_objects_and_trees_are_coherent",
)
READERS = (
    "test_natural_chat", "test_natural_rules", "test_scale_assist",
    "test_scale_chat", "test_scale_laws",
)

# Small explicit set, not a claim about all Markdown, Python or weights.
DOCS = {"README.md", "docs/NATURAL-QUESTIONS.md", "docs/CHECKPOINTS-v0.26.0.md"}
CODE = {f"experiments/{stem}.py" for stem in (
    "natural_chat", "natural_language", "natural_model", "natural_rules",
    "scale_chat", "scale_reader", "scale_assist",
)}
WEIGHTS = {f"experiments/results/{stem}_reader_v2.pt" for stem in ("scale", "natural")}
CONTEXT = {"history", "archive", "runtime", "packages", "environment", "config",
           "declared_inputs", "platform", "clean_tree"}


def first_check(changed, before, after):
    """Classify a proposed *first* check from supplied evidence, never certify.

    Context digests are an explicit contract for the mutation experiment.
    Nothing in this prototype computes a complete transitive closure.
    """
    if not changed or not isinstance(changed, (list, tuple, set, frozenset)):
        return "full"
    for state in (before, after):
        if (not isinstance(state, dict) or state.keys() != CONTEXT
                or state["clean_tree"] is not True
                or not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                           for k, v in state.items() if k != "clean_tree")):
            return "full"
    if before != after or not all(isinstance(path, str) for path in changed):
        return "full"
    paths = set(changed)
    if paths <= DOCS:
        return "docs"
    if paths <= CODE:
        return "reader"
    if paths <= WEIGHTS:
        return "weights"
    return "full"


def candidate_targets(changed, before, after):
    """None means an unresolved impact. Never launch a full run here."""
    return {
        "docs": CHECKS,
        "reader": tuple(sorted(CHECKS + READERS)),
        "weights": tuple(sorted(CHECKS + READERS)),
    }.get(first_check(changed, before, after))


def projection(rows, targets):
    """Filter without sorting away order changes or inventing missing IDs."""
    subset = {}
    for name, status in rows.items():
        if any(name == key or name.startswith(key + ".") for key in targets):
            subset[name] = status
    return subset


def outcomes_digest(rows):
    return sha256(json.dumps(list(rows.items()), separators=(",", ":")).encode()).hexdigest()


def require_match(reference, targets, replay):
    expected = projection(reference, targets)
    if (not targets or any(not projection(expected, [target]) for target in targets)
            or list(expected.items()) != list(replay.items())
            or any(v != "ok" and not v.startswith("skipped ") for v in replay.values())):
        raise ValueError("Unexplained outcome or coverage change. Require full verification.")


def parse_stream(text):
    """Parse pinned CPython 3.13 -v streams, including multiline descriptions."""
    # Failed streams contain class setup errors outside the test count.
    body = text.replace("\r\n", "\n").split("\n" + "=" * 70 + "\n", 1)[0]
    starts = list(re.finditer(r"^(test_\w+|setUpClass) \((test_\w+\.[\w.]+)\)", body, re.M))
    rows = {}
    setups = 0
    for i, match in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(body)
        found = re.findall(r"(?:^| \.\.\. )(ok|skipped .+|FAIL|ERROR)$",
                           body[match.end():end], re.M)
        method, name = match.groups()
        # In runs 1 and 2 one method emits eight skipped subtests and
        # no parent verdict. Preserve every reason under that one ID.
        if len(found) > 1 and all(v.startswith("skipped ") for v in found):
            nested = re.findall(r"^  test_\w+ \(([\w.]+)\) \(", body[match.end():end], re.M)
            if nested == [name] * len(found):
                found = ["\n".join(found)]
        if len(found) != 1 or name in rows:
            raise ValueError("Missing, ambiguous or duplicate test outcome")
        if method == "setUpClass" and found == ["ERROR"]:
            setups += 1
        elif method.startswith("test_") and name.endswith("." + method):
            rows[name] = found[0]
        else:
            raise ValueError("Unexpected test identifier")
    totals = re.findall(r"^Ran (\d+) tests in ([\d.]+)s$", text.replace("\r", ""), re.M)
    if len(totals) != 1 or not rows or int(totals[0][0]) != len(rows):
        raise ValueError("Test count mismatch")
    return rows, setups, float(totals[0][1])


def evidence(base, index):
    """Bind both retained streams to the exact published byte fingerprints."""
    tip = TIPS[index]
    folder = base / ("v026-run-" + tip[:7])
    meta = json.loads((folder / "done.json").read_bytes())
    if meta["tip"] != tip or meta["exit"] != int(index != 2):
        raise ValueError("Unexpected revision or exit status")
    receipt = (ROOT / "reports/test_gate_v026/runs.md").read_text(encoding="utf-8")
    streams = {}
    for name in ("suite.err", "suite.out"):
        raw = (folder / name).read_bytes()
        digest = sha256(raw).hexdigest()
        line = f"| {index + 1} | {name} | {len(raw):,} | `{digest}` |"
        if (line not in receipt.splitlines()
                or meta[name] != {"bytes": len(raw), "sha256": digest}):
            raise ValueError("Unverified stream")
        streams[name] = raw
    rows, setups, seconds = parse_stream(streams["suite.err"].decode("utf-8"))
    if index == 2 and (setups or len(rows) != 3322
                       or sum(v == "ok" for v in rows.values()) != 3317
                       or sum(v.startswith("skipped ") for v in rows.values()) != 5):
        raise ValueError("Reference is not the complete green run")
    if index == 2:
        published = (ROOT / "reports/test_gate_v026/outcomes.tsv").read_text(encoding="utf-8")
        if module_table(rows) != published.splitlines():
            raise ValueError("IDs, order or outcomes differ from the published receipt")
    return rows, setups, seconds


def module_table(rows):
    """Independently reconstruct the v0.26 public per-module receipt."""
    buckets = defaultdict(dict)
    for name, outcome in rows.items():
        buckets[name.split(".")[0]][name] = outcome.split(" ", 1)[0]
    table = ["module\tok\tskipped\tsha256"]
    for module, entries in sorted(buckets.items()):
        counts = Counter(entries.values())
        data = "".join(f"{name}\t{status}\n" for name, status in entries.items())
        digest = sha256(data.encode()).hexdigest()
        table.append(f"{module}\t{counts['ok']}\t{counts['skipped']}\t{digest}")
    return table


def compare_history(reference, rows, setups):
    """Audit a selected projection against *all* observed IDs and class errors."""
    bad = {k for k, v in rows.items() if v in {"FAIL", "ERROR"}}
    changed = {k for k in reference.keys() & rows.keys() if reference[k] != rows[k]}
    missing = reference.keys() - rows.keys()
    extra = rows.keys() - reference.keys()
    report = {
        "tested": len(rows), "setup_errors": setups, "missing": len(missing),
        "extra": len(extra), "changed": len(changed),
        "statuses": dict(Counter(v.split(" ", 1)[0] for v in rows.values())),
        "skip_events": sum(v.count("\nskipped ") + 1 for v in rows.values()
                           if v.startswith("skipped ")),
    }
    for label, targets in (("checks", CHECKS), ("readers", READERS), ("both", CHECKS + READERS)):
        selected = projection(rows, targets)
        try:
            require_match(reference, targets, selected)
            agrees = True
        except ValueError:
            agrees = False
        report[label] = {
            "observed": len(selected),
            "failures": sum(v == "FAIL" for v in selected.values()),
            "errors": sum(v == "ERROR" for v in selected.values()),
            "omitted_bad_methods": len(bad - selected.keys()),
            "false_agreement": agrees and (
                audit_projection(reference, rows, setups, selected, targets) == "full"
            ),
        }
    return report


def audit_projection(reference, actual, setups, selected, targets):
    """A genuine same-tip comparison needs full outcomes, even on an easy diff.

    Synthetic mutations can change an omitted check while every selected
    method still matches. Refuse that case independently of path routing.
    """
    if (not targets or not reference or setups != 0 or not actual or not selected
            or any(not isinstance(v, str) or (v != "ok" and not v.startswith("skipped "))
                   for v in actual.values())
            or list(actual.items()) != list(reference.items())):
        return "full"
    try:
        require_match(reference, targets, selected)
    except ValueError:
        return "full"
    return "observed agreement"
