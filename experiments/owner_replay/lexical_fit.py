"""Factor external direction and speaker contrasts. See LEXICAL.md."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path
from string import Formatter

import torch

from experiments.owner_choice import plain
from . import live, observer_loss, speech_fit as speech, verbs


LESSONS = "c8ab60fde825ffc85ea0b96e117ead6aab64734178cb1b0edb2d84bc92214818"
DIRECTORY = speech.source.fit.ROOT/"lexical"
METHODS = dict(basic="absent", noise="shuffled", signed="minilm",
               pairs="absent", scrambled="shuffled", grounded="minilm")
PAIRED = ("pairs", "scrambled", "grounded")
SWAPS = dict(unplugged="absent", miswired="shuffled")
SIGNS = ("<negative>", "<positive>")


def index():
    vocab = speech.source.vocabulary(speech.examples("restored"))
    words = list(vocab)[:152]
    if set(words).intersection(w for pair in observer_loss.CONTRASTS for w in pair):
        raise ValueError("Anchor word would bypass the external lexicon")
    return {w: i for i, w in enumerate((*words, *SIGNS), 4)}


class Vocabulary(dict):
    """Leave case, positions and the original tokens available to exact memory."""
    def __init__(self, dictionary, method):
        if method not in METHODS.values():
            raise ValueError("Unknown lexical treatment")
        super().__init__(index())
        self.dictionary = dictionary
        self.method = method

    def get(self, word, default=None):
        if word in self:
            return self[word]
        value = self.dictionary.score(word, self.method)
        if not value:
            return default
        return self[SIGNS[value > 0]]


def lessons():
    rows = live.read("lexical_lesson.json", LESSONS)
    if (len({r["text"] for r in rows}) != 32 or
            Counter(r["kind"] for r in rows) != {"limit": 16, "now": 16}):
        raise ValueError("Missing paired training frames")
    fields = "box items listener n owner speaker stance".split()
    for i, r in enumerate(rows):
        if sorted(k for _, k, _, _ in Formatter().parse(r["text"]) if k) != fields:
            raise ValueError("Changed lesson fields")
        for speaker, listener in (("I", "{listener}"), ("{judge}", "me")):
            for negative, verb in enumerate(observer_loss.CONTRASTS[i % 8]):
                text = r["text"].replace("{speaker}", speaker).replace(
                    "{listener}", listener).replace("{stance}", verb)
                act = int(speaker != "I" or negative)
                yield speech.Training(text, act, r["kind"], ("owner", "box"))


def examples(name):
    if name not in METHODS:
        raise ValueError("Unknown training cell")
    rows = speech.examples("restored")
    if name in PAIRED:
        rows.extend(lessons())
    return rows


def train(directory, name):
    rows = examples(name)
    vocab = Vocabulary(verbs.Dictionary(), METHODS[name])
    source = speech.source
    report = source.fit.train(directory, rows, vocab, source.ARM, speech.ACTS,
                              source.ROLES, partial(speech.render, pointers=True))
    return dict(**report, name=name, cache=verbs.CACHE_PIN, lookup=METHODS[name],
                direct=sum(r.act == 0 for r in rows), lessons=LESSONS if name in PAIRED else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=METHODS)
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        args = parser.parse_args()
        print(json.dumps(train(args.directory, args.arm), sort_keys=True, indent=2))
