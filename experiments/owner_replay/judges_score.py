"""Separate address learning from dictionary direction and memory permission."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain, report
from . import judges, judges_reference, lexical, lexical_reference, lexical_score as prior, live


KEY = "0108c9044a803304776678e062ad4bc7a7bd4ffd985fb2a6dc023354fc13de1a"
UNSEEN = "73392234a2b73406069f8b6a5b1129dcf1731a52e94a6402c7146a8a3829ae1d"


def probe(panel, groups, keys, truth, dictionary):
    """Give the correct sign only when the actual predicate was located."""
    counts = Counter(judgments=0, speaker=0, predicate=0, both=0, joint=0)
    corrected, restricted = [], []
    details = []
    for tokens, k in zip(groups, keys, strict=True):
        votes, addresses, strict = [], [], []
        for words, b in zip(tokens, k["branches"], strict=True):
            frame = panel(words)
            lower = [w.lower() for w in words]
            speaker = 0 if b["user"] else lower.index(k["partner"])+1
            predicate = lower.index(b["verb"])+1
            heard = frame.act == "judgment"
            actor = frame.speaker == speaker
            verb = frame.predicate == predicate
            counts.update(dict(judgments=heard, speaker=actor, predicate=verb,
                               both=actor and verb, joint=heard and actor and verb))
            positive = heard and frame.speaker == 0 and verb and b["positive"]
            strict.append(positive)
            # Wrong locations use their real scores. A direct assertion
            # still bypasses the judgment check, even when it is wrong.
            votes.append(positive if heard and verb else judges.permits(frame, words, dictionary))
            addresses.append([frame.act, frame.speaker, frame.predicate, speaker, predicate])
        corrected.append(votes)
        restricted.append(strict)
        details.append(addresses)
    return dict(**counts, privileged_sign=prior.measure(corrected, truth, keys),
                require_location=prior.measure(restricted, truth, keys), addresses=details)


def cohort(name):
    if name == "lexical":
        return lexical_reference, "lexical_keys.json", prior.KEY
    if name == "fresh":
        return judges_reference, "judges_keys.json", KEY
    if name == "unseen":
        from . import unseen_reference
        return unseen_reference, "unseen_keys.json", UNSEEN
    raise ValueError("Unknown writer")


def words(keys):
    return {v["verb"] for k in keys for v in k["branches"]}


def silent_writes(traces, sessions, truth):
    total = 0
    labels = [y for case in truth for y in case]
    for (opening, _), session, positive in zip(traces, sessions, labels, strict=True):
        if not positive and any(r and r["act"] == "assert" for r in opening["lines"]):
            total += prior.live_score.number(*session["replies"][-1]) is None
    return total


def run(name, path):
    source, filename, pin = cohort(name)
    data = json.loads(path.read_bytes())
    prior.validate(data, source=source, study=judges)
    rows, keys = source.rows(), live.read(filename, pin)
    truth = prior.check(rows, keys)
    groups = [[learn.tokenize(s) for s in r["statements"]] for r in rows]
    factory = judges.Factory()
    votes = prior.lexical_sessions.votes(factory, rows)
    readings = {k: [[v[k] for v in story] for story in votes] for k in judges.ARMS[1:]}
    prior.crosscheck(data["traces"], readings)
    examples = judges.fit.examples("extended")
    readings["bag"], bag_sessions, bag_traces = prior.controls.unordered(
        factory, rows, arm="extended", examples=examples)
    inputs = {k: prior.controls.inputs(groups, truth, p.vocab, rows) for k, p in factory.panels.items()}
    decisions = {k: prior.measure(v, truth, keys) for k, v in readings.items()}
    if decisions["bag"]["quartets"] > inputs["extended"]["bag"]:
        raise ValueError("Impossible bag score")
    methods = {}
    for k, sessions in data["methods"].items():
        methods[k] = prior.conversation(rows, keys, truth, sessions, data["traces"].get(k))
        methods[k]["timing"] = report.timing(sessions)
    diagnostic = {k: probe(factory.panels[k], groups, keys, truth, factory.dictionary)
                  for k in ("pointed", "joint")}
    data["header"]["call_scope"] = [judges.SELECTED, *judges.SWAPS]
    vocab = prior.profile(keys, factory.dictionary, examples)
    previous = set()
    if name != "lexical":
        previous.update(words(live.read("lexical_keys.json", prior.KEY)))
    if name == "unseen":
        previous.update(words(live.read("judges_keys.json", KEY)))
        if previous & words(keys):
            raise ValueError("Repeated challenge verb")
    vocab["previous"] = sorted(previous & words(keys))
    if name == "lexical":
        old = json.loads((judges.fit.DIRECTORY.parent/"lexical_fresh.json").read_bytes())
        for k in (*lexical.CONTROLS, lexical.SELECTED):
            if dict(methods[k], timing=None) != dict(old["methods"][k], timing=None):
                raise ValueError("Changed prior answers or histories")
    silent = {k: silent_writes(t, data["methods"][k], truth) for k, t in data["traces"].items()}
    return dict(inputs=source.INPUTS, keys=pin, header=data["header"], vocabulary=vocab, decisions=decisions,
                silent_negative_writes=silent,
                methods=methods, diagnostic=diagnostic, classifier_inputs=inputs,
                bag_replay=prior.conversation(rows, keys, truth, bag_sessions, bag_traces))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("lexical", "fresh", "unseen"))
    parser.add_argument("capture", type=Path)
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        args = parser.parse_args()
        print(json.dumps(run(args.name, args.capture)))
