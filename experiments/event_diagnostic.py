"""Person, event and grammatical addresses measured independently of Chat."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_opened
from event_reader import PIN, build, fit


def grammatical(read, dev, mode):
    totals = Counter()
    for words, tags in dev:
        predicted = read.tags(words, mode)
        if predicted is None:
            totals["disagreement"] += 1
            predicted = [0]*len(words)
        for y, p in zip(tags, predicted, strict=True):
            totals["tokens"] += 1
            for code, label in ((1, "name"), (2, "verb")):
                totals[label+"_gold"] += int(y == code)
                totals[label+"_predicted"] += int(p == code)
                totals[label+"_correct"] += int(p == y == code)
    result = dict(totals)
    for label in ("name", "verb"):
        result[label+"_f1"] = 2*totals[label+"_correct"]/(totals[label+"_gold"]+totals[label+"_predicted"])
    return result


def run(library):
    dev = [(w, t) for w, t in fit.mention_ewt.examples("dev") if len(w) < fit.reader.WIDTH]
    lemmas = fit.mention_ewt.verb_forms()
    results = {}
    for arm in fit.ARMS:
        read = build(arm, library)
        opened = event_opened.report(read, lemmas)
        if opened != event_opened.report(build(arm), lemmas):
            raise ValueError("Different tag decisions")
        results[arm] = dict(positions=opened, grammatical=grammatical(read, dev, "source"),
                            auxiliary=grammatical(read, dev, "pos") if arm != "syntax" else None,
                            calls=read.vote.calls, retries=read.vote.fallbacks)
    return dict(dev=len(dev), inputs=fit.mention_ewt.PINS, fits=PIN, arms=results, verb_forms=len(lemmas))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), fit.plain.offline():
        print(json.dumps(run(args.library), sort_keys=True, indent=2))
