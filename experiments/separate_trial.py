"""ADR 0061. Vote on the rest of the report independently of a named speaker."""

import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path

import torch

from fallback_trial import (ROOT, SEEDS, Probe, audit, digest_lf, factory, models, offline,
                            persist, request, scenario, scripts, supplied)
from owned import OpenReport, ReportReading, Speaker
from person_chat import controls
from person_trial import ARCHIVE, example, examples, key
from scope_reader import SeparatePanel
from separate_controls import cautions
from separate_history import OUTPUT as HISTORY, changed, flatten
from speaker_oracle import errors

CASES = ROOT/"separate_cases.json"
OUTPUT = ROOT/"separate_trial.json"
AUTHORS = ("be", "bf")


class First:
    """Choose the earliest saved name, ignoring the grammar."""
    def classify(self, x):
        return next((Speaker(i) for i, word in enumerate(x.turn.tokens) if word in x.people), None)


def trace(groups, owner, early):
    """Audit votes. Never give this trace, labels or session fixtures to chat."""
    rows, counts = {}, Counter()
    for name, cases in groups.items():
        for i, c in enumerate(cases):
            for lower in (False, True):
                _, reports, flags, _, _ = scenario(c, i, lower)
                for j, f in enumerate(reports):
                    t = request(f.text)
                    if not t:
                        counts["blocked"] += 1
                        continue
                    goal = ReportReading(**asdict(supplied(f)), tentative=flags[j][0], possible=flags[j][1])
                    wanted = OpenReport(**dict(asdict(goal), speaker=-1))
                    old = [net.classify(t) for net in owner.models]
                    new = [net.classify(t, separate=True) for net in owner.models]
                    p, q = owner.decide(old), early.classify(t)
                    if early.decide(new) != q:
                        raise ValueError("Changed majority")
                    data = {}
                    for name2, before, after in zip((*map(str, SEEDS), "panel"),
                                                     (*old, p), (*new, q), strict=True):
                        if isinstance(after, OpenReport):
                            if before is not None and (type(before) is not ReportReading or
                                    dict(asdict(before), speaker=-1) != asdict(after)):
                                raise ValueError("Replaced a non-speaker decision")
                        elif before != after:
                            raise ValueError("Changed a direct or other vote")
                        late = errors(before, goal)
                        separate = errors(after, wanted)
                        data[name2] = dict(late=late, separate=separate)
                    counts["late_decline"] += p is None
                    counts["separate_decline"] += q is None
                    counts["new_frame"] += p is None and isinstance(q, OpenReport)
                    counts["new_exact_frame"] += p is None and q == wanted
                    counts["exact_frame"] += q == wanted
                    rows[f"{name}{i+1}-{int(lower)}-{j}"] = data
    return dict(counts=dict(counts), rows=rows)


def overlap(groups, archive, vocab, english):
    trained = {key(x, vocab, english, "combined") for x, _ in examples(archive, vocab)}
    targets = []
    counts = Counter()
    for cases in groups.values():
        for i, c in enumerate(cases):
            if min(c["limits"][:3]) <= c["limits"][3]:
                raise ValueError("Observation exceeds earlier limit")
            for lower in (True, False):
                _, reports, _, _, _ = scenario(c, i, lower)
                for f, verb in zip(reports, ("says", "thinks"), strict=True):
                    t = request(f.text)
                    if t:
                        counts["verb"] += t.tokens.count(verb) == 1
                        counts["might"] += t.tokens.count("might") == int(i >= 6)
                    for memory in ("present", "absent"):
                        x = example(c, f.text, memory)
                        if x:
                            targets.append(key(x, vocab, english, "combined"))
    return dict(reports=len(targets), distinct=len(set(targets)), overlap=sum(k in trained for k in targets),
                wording=dict(counts))


def methods(prior, combined):
    early = dict(prior, owners=SeparatePanel(prior["owners"].models))
    yield "first", dict(early, speaker=First())
    yield "original", prior
    yield "late", dict(prior, speaker=combined)
    yield "separate", dict(early, speaker=combined)
    for seed, net in zip(SEEDS, combined.models, strict=True):
        yield f"late-{seed}", dict(prior, speaker=net)
        yield f"separate-{seed}", dict(early, speaker=net)


def paired(late, separate, groups):
    a, b = (flatten(x["rows"]) for x in (late, separate))
    result = changed(a, b)
    expected = {f"{name}{i+1}": (c["people"][1].casefold(), c["people"][0].casefold())
                for name, cases in groups.items() for i, c in enumerate(cases)}
    turns = Counter()
    for k, before in a.items():
        for wanted, old, new in zip(expected[k.split("/")[0]], before["people"], b[k]["people"], strict=True):
            turns["lost_name"] += old == wanted and new != wanted
            turns["gained_name"] += old != wanted and new == wanted
            turns["new_wrong"] += new not in (wanted, None) and new != old
            turns["removed_wrong"] += old not in (wanted, None) and old != new
    result["names"] = dict(turns)
    return result


def run(groups, archive, recorded=None):
    history = json.loads(HISTORY.read_bytes())
    with models() as (hashes, prior, pointer, panels):
        if hashes != history["hashes"] or any(digest_lf(ROOT/k) != v for k, v in history["sources"].items()):
            raise ValueError("Changed references")
        owner = prior["owners"]
        vocab, english = pointer.vocab, prior["concepts"].models[0].vocab
        design = audit(groups, vocab, authors=AUTHORS)
        inputs = overlap(groups, archive, vocab, english)
        print(design, inputs, flush=True)
        # Keep the vocabulary question check fixed. It requires a complete
        # reading and does not see the person votes or the session records.
        probe = Probe(vocab, owner, pointer)
        scores, timing, differences = {}, {}, {}
        for name, bindings in methods(prior, panels["combined"]):
            make = factory(bindings, probe)
            result, p95 = scripts(make, groups, keep="-" not in name)
            result["controls"] = controls(make, groups)
            if "-" not in name:
                result["cautions"] = cautions(make, groups)
            scores[name] = result
            timing[name] = recorded[name] if recorded else p95
            if name.startswith("separate"):
                differences[name] = paired(scores[name.replace("separate", "late")], result, groups)
            counts = result["counts"]
            print(name, *(counts[k] for k in ("exact", "wrong", "wrong_names", "observer", "complete",
                                               "families", "report_writes", "invalid_changes")),
                  "ms", round(p95, 2), flush=True)
        details = trace(groups, owner, SeparatePanel(owner.models))
        print(details["counts"], flush=True)
        return dict(hashes=hashes, design=design, inputs=inputs, trace=details, scores=scores,
                    differences=differences, warm_p95_ms=timing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()), args.archive,
                     json.loads(OUTPUT.read_bytes())["warm_p95_ms"] if args.check else None)
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
