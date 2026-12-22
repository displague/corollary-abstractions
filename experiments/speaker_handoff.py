"""ADR 0075. Does the same report survive when chat trusts its complete address tuple?"""

import argparse
from collections import Counter
import json

import torch

import amount_trial as trial
import amount_attention as reader
from owned import ReportReading, Speaker
from person_history import Registry, digest, factory, offline, persist
from target_trial import ROOT, digest_lf

OUTPUT = ROOT/"speaker_handoff.json"


class Handoff:
    """Recompute the same validated proposal on the same request, without session state."""

    def __init__(self, models, fallback):
        self.models = tuple(models)
        self.fallback = fallback
        self.events = Counter()

    def classify(self, value):
        turn = value.turn
        if len(turn.quantities) == 1:
            p = reader.resolve(turn, [m.classify(turn) for m in self.models])
            if type(p) is ReportReading:
                self.events["proposed"] += 1
                return Speaker(p.speaker)
        self.events["delegated"] += 1
        return self.fallback.classify(value)


def compare(groups, makers, expected):
    tasks = {k+str(i): trial.checks.family(c) for k, g in groups.items() for i, c in enumerate(g, 1)}
    results = {}
    for name, make in makers.items():
        a = trial.binding_checks.alternatives(make, tasks, False)
        b = trial.binding_checks.alternatives(make, tasks, True)
        direct = trial.checks.direct_chat(make, tasks, a)
        result = results[name] = dict(direct=direct, empty=a, known=b)
        if name == "original" and any(json.loads(json.dumps(r)) != expected[k] for k, r in result.items()):
            raise ValueError("Different original conversations")
        trial.previous.print_summary("handoff", name, result)
    return results


def changes(old, new):
    counts = Counter()
    for section in ("direct", "empty", "known"):
        before, after = old[section]["rows"], new[section]["rows"]
        if set(before) != set(after):
            raise ValueError("Changed population")
        for key, group in before.items():
            for rows in (group, after[key]):
                if section == "direct":
                    if [r["kind"] for r in rows] != list(trial.checks.CONTROLS):
                        raise ValueError("Changed direct order")
                elif set(rows) != set(trial.checks.CONTROLS):
                    raise ValueError("Changed control population")
            for index, kind in enumerate(trial.checks.CONTROLS):
                i = index if section == "direct" else kind
                a, b = group[i], after[key][i]
                report = kind in ("report", "reverse")
                label = section+("_report" if report else "_other")
                if section == "direct":
                    counts[label+"_pair_gain"] += b["paired"] and not a["paired"]
                    counts[label+"_pair_loss"] += a["paired"] and not b["paired"]
                    a, b = ({k: v for k, v in r.items() if k != "paired"} for r in (a, b))
                    questions = [[r[k] for k in ("question", "other_question") if k in r] for r in (a, b)]
                else:
                    questions = [r["questions"] for r in (a, b)]
                for x, y in zip(*questions, strict=True):
                    counts[section+"_new_question_write"] += y["write"] and not x["write"]
                    counts[section+"_new_question_speaker"] += y["attributed"] and not x["attributed"]
                counts[label+"_changed"] += a != b
                counts[label+"_gain"] += b["complete"] and not a["complete"]
                counts[label+"_loss"] += a["complete"] and not b["complete"]
                if section == "direct":
                    counts["new_attribution"] += b["row"]["attributed"] and not a["row"]["attributed"]
                else:
                    counts[section+"_new_write"] += b["statement"]["write"] and not a["statement"]["write"]
                    counts[section+"_new_wrong_speaker"] += b["wrong_speaker"] and not a["wrong_speaker"]
    return dict(counts)


def run():
    files = (trial.CASES, trial.HISTORY, trial.OUTPUT)
    sources = {p.name: digest_lf(p) for p in files}
    previous = json.loads(trial.OUTPUT.read_bytes())
    groups = json.loads(trial.CASES.read_bytes())
    hashes = previous["hashes"]
    if (previous["history"] != sources[trial.HISTORY.name] or previous["cases"] != sources[trial.CASES.name]
            or any(digest(ROOT/k) != h for k, h in hashes.items())):
        raise ValueError("Previous evidence changed")
    with trial.label_trial.systems() as (base, _, _, combined, probe, *_):
        if any(hashes.get(k) != h for k, h in base.items()):
            raise ValueError("Changed base weights")
        registry = Registry()
        saved, _, _ = trial.previous.source()
        trial.label_binding.register(registry, ROOT, combined["owners"], saved["examples"])
        frozen = registry.bind("owners", 1, name="binding-frozen").load()
        if frozen is None:
            raise ValueError("Missing fallback")
        reader.register(registry, ROOT, frozen, previous["training"])
        panel = registry.bind("owners", 1, name="amount-attention").load()
        if panel is None:
            raise ValueError("Missing amount reader")
        nets = (*panel.models, *frozen.models)
        before = [trial.label_trial.fingerprint(m) for m in nets]
        route = Handoff(panel.models, combined["speaker"])
        config = dict(combined, owners=panel)
        makers = dict(original=factory(config, probe), proposed=factory(dict(config, speaker=route), probe))
        result = {}
        for order in ("original", "reverse"):
            if order == "reverse":
                for cases in groups.values():
                    for case in cases:
                        for kind, texts in case["pairs"].items():
                            case["pairs"][kind] = [trial.swap(t) for t in texts]
            route.events.clear()
            scores = compare(groups, makers, previous[order]["scores"]["attention"])
            result[order] = dict(events=dict(route.events), proposed=scores["proposed"],
                                 changes=changes(scores["original"], scores["proposed"]))
        stable = trial.paired(result["original"]["proposed"], result["reverse"]["proposed"])
        if (before != [trial.label_trial.fingerprint(m) for m in nets]
                or any(digest(ROOT/k) != h for k, h in hashes.items())
                or any(sources[p.name] != digest_lf(p) for p in files)):
            raise ValueError("Changed sources or models")
    return dict(sources=sources, stable=stable, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)
