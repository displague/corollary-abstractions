"""ADR 0094, protocol 6. Plain chat.py reply diagnostics, with no dialogue credit."""

from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
import re
from statistics import median
import sys
from time import perf_counter_ns
from unittest.mock import patch

from .episodes import cases

ROOT = Path(__file__).resolve().parents[2]
TOTALS = {"regular": {"answer": 60, "ask": 60, "missing": 60}, "explicit": {"answer": 120}}


def integer(reply):
    """A single standalone integer. Any other digits also disqualify the reply."""
    if len(re.findall(r"\d+", reply)) != 1:
        return None
    match = re.search(r"(?<![\w.+−-])[+−-]?[0-9]+(?!\w)", reply)
    return int(match[0].replace("−", "-")) if match else None


@contextmanager
def offline():
    with (patch("socket.socket.connect", side_effect=AssertionError("Network")) as connect,
          patch("socket.socket.connect_ex", side_effect=AssertionError("Network")) as connect_ex):
        yield
        # Even an attempt swallowed by a fallback invalidates the run.
        connect.assert_not_called()
        connect_ex.assert_not_called()


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def _times(values):
    return dict(total_ns=sum(values), median_ns=median(values),
                p95_ns=sorted(values)[ceil(.95 * len(values)) - 1])


def replay(schedule, factory):
    """Finish all first questions before looking up any independent audit keys."""
    replies, setup, durations, trace = [], [], [], []
    profiles, digests = set(), {}
    indices = []
    for case in schedule:
        if case.revision or case.variant not in ("regular", "explicit0", "explicit1"):
            continue
        start = perf_counter_ns()
        chat = factory()
        setup.append(perf_counter_ns() - start)
        profiles.add(chat.profile)
        if chat.local or chat.scale.assist:
            raise AssertionError("Ollama enabled")
        turns = []
        start = perf_counter_ns()
        for line in (*case.lines, case.question):
            turns.append(chat.reply(line))
            if chat.local or chat.scale.assist:
                raise AssertionError("Ollama enabled")
        durations.append(perf_counter_ns() - start)
        if chat.reader not in ("loaded", "on demand") or chat.problems.status not in ("loaded", "on demand"):
            raise ValueError("Offline readers unavailable")
        replies.append((case, turns[-1]))
        trace.append((case.episode, turns))
        indices.append(digests.setdefault(_digest(turns[-1]), len(digests)))
    if len(profiles) != 1 or len({case.episode for case, _ in replies}) != len(replies):
        raise ValueError("Missing or changing chat profile, or duplicate episode")
    return replies, dict(profile=profiles.pop(), source_sha256=replies[0][0].digest,
                         timing=dict(chat_setup=_times(setup), history=_times(durations)),
                         trace_sha256=_digest(json.dumps(trace, ensure_ascii=False)),
                         distinct_replies=len(digests), reply_sha256=list(digests), reply_index=indices)


def score(replies, trusted):
    groups = defaultdict(list)
    for case, reply in replies:
        target = trusted[case.episode, 0, 1, "-"]
        kind = "regular" if case.variant == "regular" else "explicit"
        groups[kind, target["decision"]].append((reply, target))
    if {k: len(v) for k, v in groups.items()} != {
        (kind, decision): n for kind, totals in TOTALS.items() for decision, n in totals.items()
    }:
        raise ValueError("Incomplete plain chat diagnostic")

    def counts(rows):
        return dict(questions=len(rows), numeric=sum(bool(re.search(r"\d", r)) for r, _ in rows),
                    single_integer=sum(integer(r) is not None for r, _ in rows),
                    distinct_replies=len({_digest(r) for r, _ in rows}))

    result = {}
    for kind, totals in TOTALS.items():
        answerable = groups[kind, "answer"]
        result[kind] = dict(
            **counts([row for d in totals for row in groups[kind, d]]),
            answerable=len(answerable),
            exact_integer=sum(integer(r) == t["value"] for r, t in answerable),
            by_decision={d: counts(groups[kind, d]) for d in totals},
        )
    return result


def _sources():
    files = {ROOT / "chat.py", Path(__file__).resolve()}
    directories = {ROOT, ROOT / "scripts", ROOT / "experiments", Path(__file__).resolve().parent}
    for module in tuple(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if path and str(path).endswith(".py") and Path(path).parent in directories:
            files.add(Path(path))
    return {f.relative_to(ROOT).as_posix(): _digest(f.read_text(encoding="utf-8")) for f in files}


def measure():
    # Match the import path and the default constructor of the public CLI.
    sys.path.insert(0, str(ROOT / "experiments"))
    import torch
    from dialogue import Chat
    from public_chat import files

    torch.set_num_threads(1)
    checkpoints = files("default")
    with offline(), torch.inference_mode():
        runs = {name: replay(cases(name), Chat) for name in ("pilot", "fresh")}
    if files("default") != checkpoints:
        raise ValueError("Changed offline checkpoints")
    from . import audit

    populations = {name: dict(**info, **score(replies, audit.expected(name)))
                   for name, (replies, info) in runs.items()}
    return dict(schema=1, python=platform.python_version(), torch=str(torch.__version__),
                threads=1, sources=_sources(), checkpoints=checkpoints, populations=populations)


if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True, separators=(",", ":")))
