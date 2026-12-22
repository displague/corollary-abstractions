"""ADR 0060. Decompose errors on already opened conversations, without new fits."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

import torch

from fallback_trial import (CASES, OUTPUT as SOURCE, ROOT, Probe, digest_lf, factory, models,
                            offline, persist, request, scenario, scripts, supplied)
from owned import Reading, ReportReading, Speaker
from person_chat import controls
from scope_reader import FLAGS, LABELS, ROLES, encode

OUTPUT = ROOT/"speaker_oracle.json"


def decode(intent, links, speaker=None):
    """Reconstruct Detailed.classify, optionally giving only the speaker position."""
    if not torch.isfinite(intent).all() or not torch.isfinite(links).all():
        raise ValueError("Nonfinite output")
    prob, idx = intent[0].softmax(0).max(0)
    if prob < .80:
        return None, ["class"]
    label = idx.item()
    if LABELS[label] is None:
        return "other", []
    act, scope, source = LABELS[label]
    needed = (True, True, act != "ask", scope == "individual", source == "attributed")
    confidence, pos = links[0].softmax(0).max(0)
    if speaker is not None and source == "attributed":
        confidence[-1], pos[-1] = 1., speaker
    low = [key for key, use, p in zip(ROLES, needed, confidence.tolist(), strict=True) if use and p < .60]
    if low:
        return None, low
    fields = [v if use else -1 for v, use in zip(pos.tolist(), needed, strict=True)]
    if label in FLAGS:
        tentative, possible = FLAGS[label]
        return ReportReading(*LABELS[label], *fields, tentative=tentative, possible=possible), []
    return Reading(*LABELS[label], *fields), []


def errors(value, expected):
    if value is None:
        return ["decline"]
    if value == "other":
        return ["other"]
    return [k for k, v in asdict(expected).items() if getattr(value, k, None) != v]


def trace(owner, t, target):
    before, after, rows = [], [], []
    for net in owner.models:
        scores = net(*[torch.tensor([x]) for x in encode(t, net.vocab)])
        original, missing = decode(*scores)
        if original != net.classify(t):
            raise ValueError("Incorrect reconstruction")
        early, remaining = decode(*scores, speaker=target.speaker)
        before.append(original)
        after.append(early)
        rows.append(dict(missing=missing, remaining=remaining, original=errors(original, target),
                         early=errors(early, target)))
    raw = owner.decide(before)
    if raw != owner.classify(t):
        raise ValueError("Incorrect panel reconstruction")
    new = owner.decide(after)
    record = dict(seeds=rows, original=errors(raw, target), early=errors(new, target))
    return new, record


def interventions(groups, owner):
    gold, early, traces = {}, {}, {}
    other = set()
    counts = Counter()
    for name, cases in groups.items():
        for i, c in enumerate(cases):
            for lower in (False, True):
                _, reports, flags, _, _ = scenario(c, i, lower)
                for j, f in enumerate(reports):
                    t = request(f.text)
                    if t is None or t in gold:
                        raise ValueError("Blocked or duplicate report")
                    goal = ReportReading(**asdict(supplied(f)), tentative=flags[j][0], possible=flags[j][1])
                    gold[t] = goal
                    early[t], row = trace(owner, t, goal)
                    traces[f"{name}{i+1}-{int(lower)}-{j}"] = row
                    for stage in ("original", "early"):
                        counts[stage+"_exact"] += not row[stage]
                        counts.update(stage+"_"+x for x in row[stage])
                    counts["released"] += row["original"] == ["decline"] and row["early"] != ["decline"]
                    counts["released_exact"] += row["original"] == ["decline"] and not row["early"]
                    for seed in row["seeds"]:
                        counts["speaker_only_low"] += seed["missing"] == ["speaker"]
                        counts.update("low_"+x for x in seed["missing"])
                        counts.update("seed_original_"+x for x in seed["original"])
                        counts.update("seed_early_"+x for x in seed["early"])
            other.update(request(s) for j, s in enumerate(c["turns"]) if j not in (3, 4))
    if other.intersection(gold):
        raise ValueError("A test answer would leak into a nonreport turn")
    return gold, early, dict(counts=dict(counts), rows=traces)


class Late:
    def __init__(self, reports):
        self.reports = reports

    def classify(self, x):
        if x.turn not in self.reports:
            raise AssertionError("Late intervention was called outside a report")
        return Speaker(self.reports[x.turn].speaker)


class Supplied:
    def __init__(self, reports, owner):
        self.reports, self.owner = reports, owner

    def classify(self, turn):
        return self.reports[turn] if turn in self.reports else self.owner.classify(turn)


def run(groups, source):
    with models() as (hashes, prior, pointer, _):
        if hashes != source["hashes"] or digest_lf(CASES) != source["cases_sha256_lf"]:
            raise ValueError("Changed references")
        owner = prior["owners"]
        gold, early, detail = interventions(groups, owner)
        print(detail["counts"], flush=True)
        probe = Probe(pointer.vocab, owner, pointer)
        arms = dict(original=prior, late=dict(prior, speaker=Late(gold)),
                    early=dict(prior, owners=Supplied(early, owner)),
                    complete=dict(prior, owners=Supplied(gold, owner)))
        results = {}
        for name, bindings in arms.items():
            make = factory(bindings, probe)
            if controls(make, groups) != source["scores"]["original"]["controls"]:
                raise ValueError("Changed isolated controls")
            out, _ = scripts(make, groups, keep=False)
            if name == "original":
                saved = source["scores"][name]
                if saved["counts"] != out["counts"]:
                    raise ValueError("Changed ordinary chat scores")
                for k, chats in out["rows"].items():
                    for label, row in chats.items():
                        prior_row = saved["rows"][k][label]
                        if row != {a: b for a, b in prior_row.items() if a != "rows"}:
                            raise ValueError("Changed original chat outcome")
            results[name] = out
            print(name, out["counts"], flush=True)
        return dict(trace=detail, sessions=results, source_sha256_lf=digest_lf(SOURCE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(json.loads(CASES.read_bytes()), json.loads(SOURCE.read_bytes())), OUTPUT, args.write)


if __name__ == "__main__":
    main()
