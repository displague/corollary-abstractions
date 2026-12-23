"""Sealed offline replay. Never load writer labels while capturing replies."""
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import binding_public as public
import binding_reader as reader
import turn_capture as earlier
from turn_capture import old, plain, previous, session, trial


INPUT = "3827bfbc18e7b6940269454cdde96595c95b7a2d2f6c5654dae9c509aa0980a1"
READERS = (*public.METHODS, "frozen", "plain")


def histories():
    rows = old.pinned("binding_blind.json", INPUT)
    previous_rows = [*earlier.histories(), *trial.histories(), *previous.schedule()]
    if (len(rows) != 48 or len(set(map(tuple, rows))) != 48
            or any(not 2 <= len(r) <= 5 or not all(t.strip() for t in r) for r in rows)
            or any(a[:-1] != b[:-1] for a, b in zip(rows[::2], rows[1::2], strict=True))
            or len({tuple(r[:-1]) for r in rows}) != 24
            or set(map(tuple, rows)).intersection(map(tuple, previous_rows))):
        raise ValueError("Expected 24 distinct same-history pairs")
    return rows


def build():
    methods, setup = reader.compose()
    start = perf_counter_ns()
    chats = {k: reader.factory(v) for k, v in methods.items()}
    chats["plain"] = reader.factory()
    if set(chats) != set(READERS):
        raise ValueError("Different roster")
    for c in chats.values():
        c._load()
        c.problems._models()
        if c.reader != "loaded" or c.problems.status != "loaded" or c.profile != "reuse":
            raise ValueError("Different profile")
        c.reply(trial.loss.whole_chat.QUESTION)
    return chats, methods, dict(**setup, warmup_ms=(perf_counter_ns()-start)/1e6)


def run():
    rows = histories()
    chats, methods, setup = build()
    panels = {a: methods[a] for a in reader.fit.ARMS}
    before = public.snapshot(panels)
    runs = {}
    for mode, schedule in (("split", rows), ("removed", [[h[-1]] for h in rows])):
        runs[mode] = arms = {k: [] for k in READERS}
        for i, lines in enumerate(schedule):
            j = i % len(READERS)
            for name in READERS[j:]+READERS[:j]:
                arms[name].append(session(chats[name], lines))
        for a, b in zip(arms["full"], arms["typed"], strict=True):
            if dict(a, ns=None) != dict(b, ns=None):
                raise ValueError("Different replies, decisions or evidence")
    totals = {a: [v-u for v, u in zip(now, before[a], strict=True)]
              for a, now in public.snapshot(panels).items()}
    for i, lines in enumerate(rows):
        for erase in (False, True):
            actual = runs["removed" if erase else "split"]["full"][i]
            if previous.environment(chats["full"], lines, erase=erase) != (
                    actual["replies"][-1], actual["basis"], actual["traces"][-1]):
                raise ValueError("Assistant change or reset failure")
    return dict(inputs=INPUT, fits=reader.PIN, runs=runs, setup=setup,
                interventions=len(rows), panel_totals=totals)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True))
