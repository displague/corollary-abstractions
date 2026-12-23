"""Cross two grammatical subjects and supervise the source of a judgment."""
import argparse
from collections import Counter
from dataclasses import dataclass
from functools import partial
import json
from pathlib import Path
from string import Formatter

import torch

from experiments.owner_choice import learn, plain
from . import lexical_fit as lex, live, observer_loss, speech_fit, verbs


LESSONS = "ade951c86072337ee98d4671d28f8d6ae7b29acb1cfe29c29c31ffeb0dbf9676"
ARMS = ("extended", "joint", "pointed")
DIRECTORY = lex.DIRECTORY.parent/"judges"
ACTS = ("open", "outside", "judgment", "unused3", "unused4")
ROLES = ("owner", "box", "speaker", "predicate")


@dataclass(frozen=True)
class Lesson(speech_fit.Training):
    speaker: int = -1
    predicate: int = -1


def subjects():
    rows = live.read("judges_lesson.json", LESSONS)
    counts = Counter()
    for i, r in enumerate(rows):
        raw = r["text"]
        fields = [k for _, k, _, _ in Formatter().parse(raw) if k]
        if sorted(fields) != "box items listener n owner speaker stance".split():
            raise ValueError("Changed subject frame")
        counts[r["kind"], fields.index("speaker") < fields.index("listener")] += 1
        for speaker, listener in (("I", "{listener}"), ("{judge}", "I")):
            for negative, word in enumerate(observer_loss.CONTRASTS[i % 8]):
                text = raw.replace("{speaker}", speaker).replace(
                    "{listener}", listener).replace("{stance}", word)
                yield speech_fit.Training(text, int(speaker != "I" or negative),
                                          r["kind"], ("owner", "box"))
    if len(set(r["text"] for r in rows)) != 32 or counts != {
            (kind, first): 8 for kind in ("now", "limit") for first in (True, False)}:
        raise ValueError("Unbalanced speaker order")


def skeleton(text):
    return learn.tokenize(text.format(**{w: w for w in speech_fit.source.FIELDS}))


def examples(name):
    if name not in ARMS:
        raise ValueError("Unknown judgment arm")
    rows = speech_fit.examples("restored")
    anchors = {w for pair in observer_loss.CONTRASTS for w in pair}
    for r in (*lex.lessons(), *subjects()):
        tokens = skeleton(r.text)
        verb, = [t for t in tokens if t in anchors]
        speaker = tokens.index("judge")+1 if "{judge}" in r.text else 0
        act = r.act if name == "extended" else ACTS.index("judgment")
        rows.append(Lesson(r.text, act, r.kind, r.supervised, r.first_person, r.property_act,
                           speaker, tokens.index(verb)+1))
    return rows


def render(row, rng, *, factored):
    tokens, targets = speech_fit.render(row, rng, pointers=True)
    # Keep original labels and the training multiplicity on the 1,000 old
    # frames. On new judgments only the final two heads change their task.
    if isinstance(row, Lesson) and factored:
        base = skeleton(row.text)
        box = base.index("box")+1
        delta = len(tokens)-len(base)
        if delta < 0 or targets[1] != box + delta:
            raise ValueError("Unexpected modifier position")
        for j, pos in enumerate((row.speaker, row.predicate), start=2):
            targets[j] = pos + delta if pos >= box else pos
        if tokens[targets[3]-1] != base[row.predicate-1]:
            raise ValueError("Changed judgment address")
    return tokens, targets


def method(name):
    return "absent" if name == "pointed" else "minilm"


def train(directory, name):
    source = speech_fit.source
    rows = examples(name)
    vocab = lex.Vocabulary(verbs.Dictionary(), method(name))
    # The old renderer oversamples fully labelled examples by their role
    # tuple. Preserve this schedule and the role labels on older examples.
    report = source.fit.train(directory, rows, vocab, source.ARM, ACTS, source.ROLES,
                              partial(render, factored=name != "extended"))
    return dict(**report, name=name, cache=verbs.CACHE_PIN, lookup=method(name),
                judgment_roles=ROLES, sources=[lex.LESSONS, LESSONS])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        args = parser.parse_args()
        print(json.dumps(train(args.directory, args.arm), sort_keys=True, indent=2))
