"""Check new speaker choices on the existing controls before revealing BA/BB."""

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
import json

import torch

from gap_history import (HISTORY, ROOT, Probe, Registry, digest, factory, observed, offline,
                         old_edits, persist, prior_lessons, readers, regressions, retained, state)
import gap_trial as gap
import name_adjacency as adjacency
from owned import SpeakerInput, interpret, request
from person_reader import ARMS, DIRECTORY, SEEDS, register
import speaker_inputs

OUTPUT = ROOT/"person_history.json"


@contextmanager
def models():
    with readers() as (hashes, prior, pointer):
        if hashes != json.loads(HISTORY.read_bytes())["hashes"]:
            raise ValueError("Changed dependencies")
        registry = Registry()
        register(registry, ROOT)
        panels = {}
        nets = []
        for arm in ARMS:
            panel = registry.bind("speaker", 1, name=arm).load()
            if panel is None:
                raise ValueError("Missing speaker checkpoints")
            panels[arm] = panel
            for s, reader in zip(SEEDS, panel.models, strict=True):
                path = DIRECTORY/f"{arm}-{s}.pt"
                hashes[path.relative_to(ROOT).as_posix()] = digest(path)
                if pointer.vocab != reader.network.vocab:
                    raise ValueError("Different vocabularies")
                nets.append(reader.network)
                if reader.base is not None:
                    nets.append(reader.base)
        before = [state(m) for m in nets]
        yield hashes, prior, pointer, panels
        if before != [state(m) for m in nets]:
            raise AssertionError("Inference changed a model")


def roster_check(prior, probe, baseline, *, create=None):
    owner = prior["owners"]
    if create is None:
        create = factory(prior, probe)
    questions = {k: Counter() for k in ("rules", "edits", "lessons")}
    old = retained(observed(create, questions["rules"]))
    dev = dict(**old_edits(observed(create, questions["edits"]), owner, detailed=True),
               **prior_lessons(observed(create, questions["lessons"]), owner,
                               prior["report_vocabulary"], detailed=True))
    record = dict(retained=old, development=dev, first={}, missed={}, questions=questions)
    record["failures"] = regressions(baseline, json.loads(json.dumps(record)))
    print("earlier changes", len(record["failures"]), record["failures"][:6], flush=True)
    return record


def swaps(prior, panels):
    data = json.loads(speaker_inputs.OUTPUT.read_bytes())["rows"]
    result = {}
    for label, panel in {"original": None, **panels}.items():
        stats, decisions = Counter(), {}
        for key, row in data.items():
            if row.get("ineligible"):
                continue
            pair = []
            for text, expected in zip(row["texts"], row["required"], strict=True):
                t = request(text)
                original = prior["owners"].classify(t)
                if panel is None:
                    speaker = getattr(original, "speaker", None)
                else:
                    choice = panel.classify(SpeakerInput(t, frozenset(row["names"])))
                    speaker = choice.index if choice else None
                right = speaker == expected["speaker"]
                valid = bool(interpret(t, original, text))
                exact = right and valid and dict(asdict(original), speaker=speaker) == expected
                stats["speaker"] += right
                stats["exact"] += exact
                pair.append(dict(position=speaker, right=right, exact=exact))
            stats["pairs"] += all(x["right"] for x in pair)
            stats["exact_pairs"] += all(x["exact"] for x in pair)
            decisions[key] = pair
        print(label, stats, flush=True)
        result[label] = dict(counts=dict(stats), rows=decisions)
    return result


def speaker(row):
    d = row["decision"]
    return d["claim"]["speaker"] if d else None


def compare(make, groups, baseline):
    """The only change is a speaker binding. Preserve every changed branch and its verdict."""
    stats, changed, speakers = Counter(), {}, {}
    for name, rows in groups.items():
        now = gap.sessions(make, rows, keep=True)
        old = baseline[name]["sessions"]
        stats.update(now["counts"])
        for i, (family, earlier) in enumerate(zip(now["rows"], old["rows"], strict=True)):
            for j, a, b in zip(gap.REPORTS, family, earlier, strict=True):
                for word, new, before in zip(gap.MEANINGS, a, b, strict=True):
                    key = f"{name}{i+1}-{j}-{word}"
                    claims, _ = gap.targets(rows[i], i, word)
                    steps = new.pop("steps")
                    for which, step, target in (("early", 2, claims[j]), ("resume", 4, claims[j]),
                                                ("swap", 6, claims[5-j])):
                        old_name = speaker(before["steps"][step])
                        new_name = speaker(steps[step])
                        was_wrong = old_name is not None and old_name != target.speaker
                        now_wrong = new_name is not None and new_name != target.speaker
                        stats[which+"_old_wrong_name"] += was_wrong
                        stats[which+"_wrong_name"] += now_wrong
                        stats[which+"_introduced"] += now_wrong and not was_wrong
                        stats[which+"_fixed"] += was_wrong and new_name == target.speaker
                        if old_name != new_name or was_wrong:
                            speakers[key+"-"+which] = dict(expected=target.speaker,
                                                            before=old_name, now=new_name)
                    previous = {k: v for k, v in before.items() if k != "steps"}
                    if new != previous:
                        changed[key] = dict(before=previous, now=new)
                    for k in ("complete", "resumed", "swapped"):
                        stats["lost_"+k] += before[k] and not new[k]
                        stats["gained_"+k] += new[k] and not before[k]
    print(*(stats[k] for k in ("complete", "families", "lost_complete", "gained_complete",
                               "wrong_replay", "wrong_reverse", "unsafe")), flush=True)
    return dict(counts=dict(stats), changed=changed, speakers=speakers)


def run(*, policy=None):
    for trial in (gap, adjacency):
        result = json.loads(trial.OUTPUT.read_bytes())
        if (gap.digest_lf(trial.CASES) != result["cases_sha256_lf"]
                or gap.digest_lf(HISTORY) != result["history_sha256_lf"]):
            raise ValueError("Changed earlier cases or history")
    if json.loads(speaker_inputs.OUTPUT.read_bytes())["source_sha256_lf"] != gap.digest_lf(adjacency.OUTPUT):
        raise ValueError("Changed adjacency reference")
    with models() as (hashes, prior, pointer, panels):
        if policy is not None:
            from speaker_policy import Policy
            panels = {policy: Policy(policy, prior["owners"], panels["combined"])}
        addresses = swaps(prior, panels)
        probe = Probe(pointer.vocab, prior["owners"], pointer)
        updated = dict(prior, speaker=panels[policy or "combined"])
        baseline = json.loads(HISTORY.read_bytes())["results"]["checked"]
        earlier = roster_check(updated, probe, baseline)
        groups = json.loads(gap.CASES.read_bytes())
        old = json.loads(gap.OUTPUT.read_bytes())["scores"]["checked"]
        checks = dict(aw_ax=compare(factory(updated, probe), groups, old))
        groups = json.loads(adjacency.CASES.read_bytes())
        previous = json.loads(adjacency.OUTPUT.read_bytes())["scores"]
        for name, (m, lower) in adjacency.DESIGN.items():
            data = {k: [adjacency.variant(c, modified=m, lower=lower) for c in rows]
                    for k, rows in groups.items()}
            checks[name] = compare(factory(updated, probe), data, previous[name]["checked"])
            if name == "both":
                checks["both_supplied"] = compare(factory(updated, gap.Provided(data)), data,
                                                   previous[name]["supplied"])
        paths = (gap.CASES, gap.OUTPUT, HISTORY, adjacency.CASES, adjacency.OUTPUT, speaker_inputs.OUTPUT)
        return dict(hashes=hashes, addresses=addresses, earlier=earlier, checks=checks,
                    sources={p.name: gap.digest_lf(p) for p in paths})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
