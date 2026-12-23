"""Audit out-of-process unittest start observations on a completed discovery run.

Bounds describe arrival of complete test-start records in the stderr file. They
include fixture transitions, buffering and observer uncertainty; they cannot
isolate test execution or fixture setup. No release eligibility is inferred.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import re

START = re.compile(rb"^(test_\w+) \(((?:test_\w+\.)+[\w.]+)\)", re.M)
OUTCOME = re.compile(rb"(?:^| \.\.\. )(ok|skipped .*|FAIL|ERROR|expected failure|unexpected success)$", re.M)
SUMMARY = re.compile(rb"^Ran (\d+) tests in (\d+(?:\.\d+)?)s\n\nOK(?: \(skipped=(\d+)\))?\n\Z", re.M)
# Observer rounds perf-counter timestamps to milliseconds and reads UTC after
# each sample. Reject larger inconsistencies and widen inferred poll boundaries.
CLOCK_TOLERANCE = 0.250
ROUNDING = 0.002


def require(condition: bool, description: str) -> None:
    if not condition:
        raise ValueError(description)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def utc(value: str) -> datetime:
    stamp = datetime.fromisoformat(value)
    require(stamp.utcoffset() == timedelta(0), "expected UTC timestamp")
    return stamp.astimezone(timezone.utc)


def seconds(start: datetime, end: datetime) -> float:
    return (end - start).total_seconds()


def ordered_results(raw: bytes) -> tuple[list[re.Match], list[tuple[str, str, str]], float]:
    starts = list(START.finditer(raw))
    require(bool(starts), "no test starts")
    rows = []
    for i, start in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(raw)
        block = raw[start.end():end].replace(b"\r\n", b"\n")
        outcomes = OUTCOME.findall(block)
        require(len(outcomes) == 1, "ambiguous test outcome")
        method, name = (part.decode("ascii") for part in start.groups())
        if not name.endswith("." + method):
            name += "." + method
        outcome = outcomes[0].decode("utf-8")
        status = "skipped" if outcome.startswith("skipped ") else outcome
        require(status in ("ok", "skipped"), "non-green test outcome")
        rows.append((name, status, outcome))
    require(len({name for name, _, _ in rows}) == len(rows), "duplicate test ID")
    summary = SUMMARY.search(raw.replace(b"\r\n", b"\n"))
    require(summary is not None, "missing green unittest summary")
    require(int(summary[1]) == len(rows), "summary test count mismatch")
    require(int(summary[3] or 0) == sum(status == "skipped" for _, status, _ in rows),
            "summary skip count mismatch")
    return starts, rows, float(summary[2])


def observation_bounds(lines: bytes, raw: bytes, starts: list[re.Match],
                       launch: datetime, exit_time: datetime) -> list[tuple[float | None, float, int]]:
    """One interval per completed header; the first sample may lack a left edge."""
    ends = [start.end() for start in starts]
    bounds = []
    previous = None
    origin = None
    terminal = False
    duration = seconds(launch, exit_time)
    for index, line in enumerate(lines.splitlines()):
        require(not terminal, "observer record after terminal row")
        item = json.loads(line)
        require(isinstance(item, list) and len(item) == 6, "bad observer row")
        stamp_value, elapsed, delta, offset, seen, terminal = item
        require(isinstance(stamp_value, str), "bad observer timestamp")
        require(type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0,
                "bad observer elapsed seconds")
        require(type(offset) is int and 0 <= offset <= len(raw), "bad observer byte offset")
        require(type(seen) is int and seen == bisect_right(ends, offset),
                "observer start count disagrees with raw bytes")
        require(type(terminal) is bool, "bad observer terminal flag")
        stamp = utc(stamp_value)
        observed = seconds(launch, stamp)
        require(observed >= 0, "observer predates process launch")
        if previous is None:
            require(delta is None, "initial observer row has a prior poll")
            origin = observed - elapsed
            lower = None
        else:
            old_observed, old_elapsed, old_offset, old_seen = previous
            require(type(delta) in (int, float) and math.isfinite(delta) and delta > 0,
                    "bad observer poll delta")
            require(observed >= old_observed and elapsed >= old_elapsed and offset >= old_offset,
                    "observer clock or byte offset reversed")
            require(delta <= elapsed - old_elapsed + ROUNDING, "observer poll delta exceeds elapsed gap")
            require(abs(observed - elapsed - origin) <= CLOCK_TOLERANCE,
                    "observer UTC/perf-counter drift")
            require(offset > old_offset or terminal, "unexpected unchanged observer row")
            # The observer omits empty polls. We assume the log is intact
            # and that read-to-sample lag fits the tolerance. Clock agreement
            # alone cannot detect a delay between the read and both clocks.
            lower = max(0.0, old_observed - CLOCK_TOLERANCE,
                        observed - delta - CLOCK_TOLERANCE - ROUNDING)
        upper = min(observed, duration)
        if seen > len(bounds):
            require(lower is None or lower <= upper, "observed new starts after process exit")
            bounds.extend([(lower, upper, index)] * (seen - len(bounds)))
        if terminal:
            require(offset == len(raw) and seen == len(starts), "stale terminal observer row")
            require(observed >= duration, "terminal observation precedes process exit")
        previous = observed, elapsed, offset, seen
    require(terminal and len(bounds) == len(starts), "missing complete terminal observation")
    return bounds


def interval(left: tuple[float | None, float, int], right: tuple[float | None, float, int]) -> dict:
    low, high, batch = left
    next_low, next_high, next_batch = right
    return {
        "lower_s": None if next_low is None else round(max(0.0, next_low - high), 6),
        "upper_s": None if low is None else round(max(0.0, next_high - low), 6),
        "ambiguous": low is None or next_low is None or batch == next_batch or next_low <= high,
    }


def analyze(directory: Path) -> dict:
    run = json.loads((directory / "run.json").read_bytes())
    done = json.loads((directory / "done.json").read_bytes())
    for key in ("tip", "start", "pid"):
        require(run[key] == done[key], "run and completion metadata disagree")
    require(re.fullmatch(r"[0-9a-f]{40}", done["tip"]) is not None, "bad tested revision")
    require(type(done["exit"]) is int and done["exit"] == 0, "suite did not exit green")
    launch, exit_time = utc(done["start"]), utc(done["end_utc"])
    duration = seconds(launch, exit_time)
    require(duration >= 0, "process exit precedes launch")
    streams = {}
    for name in ("suite.err", "suite.out"):
        data = (directory / name).read_bytes()
        require(done[name] == {"bytes": len(data), "sha256": digest(data)}, "suite stream receipt mismatch")
        streams[name] = data
    starts, rows, reported_seconds = ordered_results(streams["suite.err"])
    arrival = (directory / "arrival.jsonl").read_bytes()
    require(arrival.endswith(b"\n"), "incomplete final observer line")
    bounds = observation_bounds(arrival, streams["suite.err"], starts, launch, exit_time)
    bounds.append((duration, duration, -1))
    modules = []
    first = 0
    for name, group in itertools.groupby(rows, key=lambda row: row[0].split(".")[0]):
        block = list(group)
        end = first + len(block)
        counts = Counter(row[1] for row in block)
        outcome_bytes = "".join(f"{ident}\t{status}\n" for ident, status, _ in block).encode()
        modules.append({"module": name, "ok": counts["ok"], "skipped": counts["skipped"],
                        "status_sha256": digest(outcome_bytes),
                        "first_start_s": bounds[first][:2], "next_start_or_exit_s": bounds[end][:2],
                        **interval(bounds[first], bounds[end])})
        first = end
    require(len({row["module"] for row in modules}) == len(modules), "noncontiguous module order")
    counts = Counter(row[1] for row in rows)
    return {"schema": "discovery-intervals/1", "tip": done["tip"],
            "launch_to_exit_s": duration, "unittest_s": reported_seconds,
            "ok": counts["ok"], "skipped": counts["skipped"],
            "ordered_outcomes_sha256": digest(json.dumps(rows, separators=(",", ":")).encode()),
            "streams": {name: done[name] for name in streams},
            "observer_sha256": digest(arrival),
            "assumptions": {"intact_observer": True, "max_read_to_sample_s": CLOCK_TOLERANCE,
                            "measure": "visibility of complete test headers"},
            "launch_to_first_start": interval((0.0, 0.0, -2), bounds[0]),
            "modules": modules}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    try:
        result = analyze(args.run_directory)
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        # OS and malformed JSON errors may contain paths or arbitrary input.
        parser.exit(1, f"discovery interval audit failed ({type(exc).__name__})\n")
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
