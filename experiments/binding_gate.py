"""Opened gate intervention and spelling control. See BINDING.md."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import binding_replay as archive
import binding_score as score
import turn_operands as operands
from binding_reader import trial, wide, ROOT, fit
from binding_replay import reader, replay
from turn_width import public
from quantity_literals import NUM


def overlap(words, query):
    """Rank visible digit mentions without keys, labels, parts of speech or a learned vocabulary."""
    linked = set(query)
    scores = []
    for i, word in enumerate(words):
        if word.isdigit():
            weight = sum(Fraction(1, 1+abs(i-j)) for j in range(max(i-4, 0), min(len(words), i+5))
                         if words[j] in linked)
            scores.append(weight)
    if len(scores) < 2:
        raise ValueError("Need two mentions")
    return sorted(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:2])


def audit(rows, histories, keys):
    """Match both selectors on admitted three or four quantity sources."""
    seen = {}
    prior = Counter()
    last = Counter()
    choices = Counter()
    too_long = 0
    for row, lines, key in zip(rows, histories, keys, strict=True):
        for j, (reply, trace, step) in enumerate(zip(row["replies"], row["traces"], row["decisions"], strict=True)):
            if step:
                d = step["distance"]
                if not 1 <= d <= j:
                    raise ValueError("Bad memory distance")
                words, query = map(fit.base.tokens, (lines[j-d], lines[j]))
                too_long += len(words)+len(query)+1 > trial.reader.fit.reader.WIDTH
            if j == len(lines)-1:
                last[step["stage"] if step else "no attempt"] += 1
                if (step and step["allowed"] and key and key["source"] == j-d
                        and 3 <= sum(w.isdigit() for w in words) <= 4 and "outcome" in step):
                    truth = sorted(key["slots"])
                    local = overlap(words, query) == truth
                    learned = list(step.get("pair", ())) == truth
                    choices["both" if local and learned else "overlap" if local else "reader" if learned else "neither"] += 1
                continue
            prefix = tuple(lines[:j+1])
            numeric = isinstance(public.public.extract(reply), Fraction)
            route = None
            if numeric:
                route = ("other" if not trace else "standalone" if not trace["prior"]
                         else "memory" if "distance" in trace else "other_prior")
                prior[route] += 1
            if seen.setdefault(prefix, (reply, route)) != (reply, route):
                raise ValueError("Identical prefix with different outcome")
    unique = Counter(route for _, route in seen.values() if route)
    return dict(prior=prior, unique=unique, prefixes=len(seen), stages=last, width=too_long, selected=choices)


def writers(instance, groups):
    record = {}
    for label, histories, keys in groups:
        rows = [trial.session(instance, lines) for lines in histories]
        values = score.grade.numbers(rows, public.public.extract, -1)[0]
        grades = score.grade.marks(values, keys)
        evidence = replay.turn_bounds.bounds.evidence(rows, histories, keys)
        extra = audit(rows, histories, keys)
        record[label] = dict(**extra, codes=grades["codes"], right=grades["right"], wrong=grades["wrong"],
                             unscored=grades["unscored"], unsafe=grades["unsupported"], exact=evidence["exact"],
                             digest=replay.old.ROLE._digest([dict(row, ns=None) for row in rows]))
    return record


def run():
    methods, _ = reader.compose()
    pairs, labels, _ = public.schedule()
    targets, _ = wide.equations.public_rows()
    keys = [None if t.target is None or max(t.target[1:]) >= t.body.count(NUM)
            else dict(source=0, slots=t.target[1:]) for t in targets]
    fresh = score.capture.histories()
    groups = [*archive.groups(), ("six", fresh, score.labels(fresh, score.old.pinned("binding_keys.json", score.KEY)))]
    known = json.loads((ROOT/"binding_public.json").read_bytes())
    earlier = json.loads((ROOT/"binding_replay.json").read_bytes())["opened"]
    sixth = json.loads((ROOT/"binding_grade.json").read_bytes())["split"]
    output = {}
    for name in ("full", "wide"):
        for gate in (("ordered", "open", "closed") if name == "full" else ("ordered", "open")):
            policy = methods[name]
            if gate != "ordered":
                policy = replace(policy, permit=lambda _a, _b, allow=gate == "open": allow)
            instance = reader.factory(policy)
            instance.reply(trial.loss.whole_chat.QUESTION)
            rows = [trial.session(instance, pair) for pair in pairs]
            reference = known["methods"][name]["public"]
            grades = public.score(rows, pairs, labels, fallback=trial.grade.FALLBACK)
            effect = wide.attribution(rows, grades, reference, targets, pairs)
            operands.audit(pairs, labels, rows, dict(public=grades, evidence=effect), targets)
            extra = audit(rows, pairs, keys)
            opened = writers(instance, groups)
            if gate == "ordered":
                if grades["answers"] != reference["answers"] or any(
                        opened[k]["digest"] != v["digest"] for k, v in earlier[name].items()):
                    raise ValueError("Frozen decisions changed")
                last = sixth[name]
                if (last["strict"]["codes"] != opened["six"]["codes"]
                        or last["evidence"]["exact"] != opened["six"]["exact"]
                        or len(last["strict_prior_numbers"]) != opened["six"]["prior"].total()):
                    raise ValueError("Sixth writer scores changed")
            if grades["first_numbers"] != extra["prior"].total():
                raise ValueError("Unaccounted first number")
            for item in ("timing", "total_ms_per_correct"):
                del grades[item]
            initial = public.history.digest([row["replies"][0] for row in rows])
            output[name+"-"+gate] = dict(writers=opened, public=dict(**extra, **grades, effect=effect, initial=initial))
    checked = known["methods"]["full"]["selection"]["multiple"]
    counts = output["full-ordered"]["public"]["selected"]
    if counts.total() != checked["admitted"] or counts["both"]+counts["reader"] != checked["correct"]:
        raise ValueError("Changed eligible public pairs")
    if len({r["public"]["initial"] for r in output.values()}) != 1:
        raise ValueError("Unexpected first-turn change")
    return dict(fits=reader.PIN, source=known["source"], inputs=score.capture.INPUT, methods=output)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
