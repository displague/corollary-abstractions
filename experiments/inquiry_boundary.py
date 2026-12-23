"""Opened turn-boundary diagnostic. Keep the gate, vote and executor frozen."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_bounds as bounds
import inquiry_score as score
from inquiry_capture import chat, histories, plain, previous, reader
import paired_arithmetic as arithmetic
from quantity_literals import parse


SPLITS = ("inferred", "turn", "zero")
ARMS = ("overlap", "ordered", "guarded")


@dataclass(frozen=True, kw_only=True)
class SplitPanel(arithmetic._Panel):
    """Use the panel's original parser and proposal format around the same kernel."""
    original: object
    source: object
    split: str
    log: list

    def _decide(self, sample):
        text, inferred = sample
        start = len(self.source.words)
        if text.words[:start] != self.source.words or text.values[:2] != self.source.values:
            raise ValueError("Memory source changed")
        offset = {"inferred": inferred, "turn": start, "zero": 0}[self.split]
        self.log.append((inferred, start, offset))
        if offset >= len(text.words):
            # Empty after projection or punctuation removal. There is no request to pool.
            return None, None
        return self.original._decide((text, offset))


class Attempt(chat.Attempt):
    def __init__(self, policy, split):
        super().__init__(policy)
        self.split = split
        self.offsets = []

    def resolve(self, raw, candidates):
        source = chat.choose(candidates, reader.fit.tokens(raw))[1]
        saved = self.policy
        panel = saved.arithmetic
        split = SplitPanel(panel.mode, panel.models, panel.quorum, original=panel,
                           source=parse(source), split=self.split, log=self.offsets)
        self.policy = replace(saved, arithmetic=split)
        try:
            return super().resolve(raw, candidates)
        finally:
            # The current-message fallback must use the original arithmetic policy.
            self.policy = saved


class Trial(chat.Trial):
    def __init__(self, policy, split):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy, split))


def capture(policy, split, lines):
    instance = Trial(policy, split)
    sessions = [chat.diagnose(instance, history) for history in lines]
    rows = [dict(replies=[r["reply"] for r in turns], traces=[r["trace"] for r in turns])
            for turns in sessions]
    values = bounds.grade.numbers(rows, bounds.loss.public_chat.extract, -1)[0]
    offsets = instance.candidate.offsets
    return dict(sessions=sessions, rows=rows, values=values,
                calls=len(offsets), missed_turns=sum(i != t for i, t, _ in offsets),
                changed_offsets=sum(i != s for i, _, s in offsets))


def compare(before, after, labels):
    gained, lost, earlier, final, unsupported = [], [], [], [], []
    for i, (a, b, x, y, key) in enumerate(zip(
            before["rows"], after["rows"], before["values"], after["values"], labels, strict=True), 1):
        if a["replies"][-1] != b["replies"][-1]:
            final.append(i)
        earlier.extend([i, j] for j, (u, v) in enumerate(
            zip(a["replies"][:-1], b["replies"][:-1], strict=True), 1) if u != v)
        if key["value"] is None:
            if x != y:
                unsupported.append(dict(id=i, before=None if x is None else str(x),
                                        after=None if y is None else str(y)))
        elif x != y:
            if x == key["value"]:
                lost.append(i)
            if y == key["value"]:
                gained.append(i)
    return dict(gained=gained, lost=lost, changed_unsupported=unsupported,
                changed_earlier=earlier, changed_final=final)


def run():
    root = chat.study.ROOT
    replay = json.loads((root/"inquiry_replay.json").read_bytes())
    grade = json.loads((root/"inquiry_grade.json").read_bytes())
    if grade["ordered"] != score.ORDERED or grade["fits"] != reader.PIN or replay["weights"] != reader.PIN:
        raise ValueError("Changed baseline")
    models, _ = previous.methods()
    policies, _ = reader.compose(models)
    fresh = histories()
    groups = [*bounds.opened(), ("four", fresh, score.labels(fresh, score.old.pinned("inquiry_keys.json", score.KEY)))]
    report = {}
    for name in ARMS:
        report[name] = {}
        for writer, lines, keys in groups:
            results = {}
            for split in SPLITS:
                current = capture(policies[name], split, lines)
                row = bounds.grade.marks(current["values"], keys)
                row["digest"] = bounds.ROLE._digest(current["sessions"])
                row["exact"] = bounds.evidence(current["rows"], lines, keys)["exact"]
                if split == "inferred":
                    baseline = current
                    if writer == "four":
                        original = grade["split"][name]
                        if (row["codes"] != original["strict"]["codes"]
                                or row["exact"] != original["evidence"]["exact"]):
                            raise ValueError("Changed inquiry replay")
                    else:
                        original = replay["opened"][name][writer]
                        if row["codes"] != original["codes"] or row["digest"] != original["digest"]:
                            raise ValueError("Changed earlier writer")
                row.update(compare(baseline, current, keys))
                for field in ("calls", "missed_turns", "changed_offsets"):
                    row[field] = current[field]
                results[split] = row
            report[name][writer] = results
    return dict(ordered=score.ORDERED, weights=reader.PIN, writers=report)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
