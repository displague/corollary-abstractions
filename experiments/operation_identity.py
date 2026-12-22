"""Post-hoc audit of the exchange pair, after a reviewer reported a collision.

Before replay I expect the pair to differ in the original vocabulary, but
all four inputs, all logits and the chosen program to coincide on each of
three seeds after the reviewer's rename. I expect exchanging the unseen
names or using fresh ones to preserve this collision. Anonymous word IDs
should separate the two targets under every rename, changing at just the
queried token. This tests distinguishability alone. No reader consumes the
new IDs and no improvement in accuracy is implied.
"""

import json
import re

from operation_probes import PROBES
from operation_program import Program, Python
from quantity_literals import parse


def anonymous(text):
    """Local equality pattern over every masked token, including unknown words."""
    seen = {}
    return tuple(seen.setdefault(word, len(seen) + 1) for word in text.words)


def exchange():
    # Names identify edits to this fixture only. The channel sees ordinary tokens.
    rows = [(q, p, a) for pair, q, p, a in PROBES if pair == "exchange"]
    questions, programs, answers = zip(*rows, strict=True)
    views = {"original": tuple(map(parse, questions))}
    for label, a, b in (("review", "Zivren", "Kaizup"), ("swap", "Kaizup", "Zivren"),
                        ("fresh", "Lurvax", "Kemzo")):
        rename = {"Ren": a, "Kai": b}
        views[label] = tuple(parse(re.sub(r"\b(Ren|Kai)\b", lambda m: rename[m[0]], q))
                             for q in questions)
    if len(rows) != 2 or answers[0] != -answers[1] or not answers[0]:
        raise ValueError("Expected opposite nonzero answers")
    for pair in views.values():
        if (pair[0].values != pair[1].values or pair[0].words == pair[1].words
                or tuple(Program.decode(p).execute(t.values, Python)
                         for t, p in zip(pair, programs, strict=True)) != answers):
            raise ValueError("Exchange control changed")
    return views, programs, answers


def replay(model, views):
    import torch
    from operation_reader import encode

    texts = [text for pair in views.values() for text in pair]
    unknown = set().union(*(set(t.words) for t in texts[2:])) - set(texts[0].words)
    if len(unknown) != 4 or unknown.intersection(model.vocab):
        raise ValueError("Expected four new words outside the vocabulary")
    # Keep batch positions fixed. Identical inputs in different rows of an
    # eight-row batch differed by up to 7.16e-7 in the original CPU replay.
    pairs, tensors = {}, {}
    for label, pair in views.items():
        inputs = encode(pair, model.vocab, model.blind)
        with torch.inference_mode():
            scores = model(*inputs)
        tensors[label] = (*inputs, scores)
        pairs[label] = dict(equal_inputs=[torch.equal(x[0], x[1]) for x in inputs],
                            equal_logits=torch.equal(scores[0], scores[1]),
                            programs=model.predict_many(pair))
    return dict(original=pairs["original"], review=pairs["review"],
                further_renames_match=all(pairs[k] == pairs["review"] for k in ("swap", "fresh"))
                and all(torch.equal(x, y) for k in ("swap", "fresh")
                        for x, y in zip(tensors["review"], tensors[k], strict=True)))


def main():
    import operation_trial as trial
    import torch

    torch.set_num_threads(1)
    models, _ = trial.models(trial.WEIGHTS, json.loads(trial.RECORD.read_bytes())["weights"])
    views, programs, answers = exchange()
    codes = {k: tuple(map(anonymous, pair)) for k, pair in views.items()}
    left, right = codes["original"]
    differing = [i for i, (a, b) in enumerate(zip(left, right, strict=True)) if a != b]
    readers = {seed: replay(models[f"words-{seed}"], views) for seed in trial.SEEDS}
    print(json.dumps(dict(programs=programs, answers=answers, readers=readers,
                          anonymous_differences=differing,
                          rename_invariant=len(set(codes.values())) == 1), sort_keys=True))


if __name__ == "__main__":
    main()
