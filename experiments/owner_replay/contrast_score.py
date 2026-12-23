"""Read standalone sentence pairs with the four frozen panels. See FACT_LOSS.md."""
from dataclasses import astuple
import json

import torch

from experiments.owner_choice import learn, plain
from . import frame_inputs, initial_facts, live, observer_vote, verbs


INPUTS = "0eaaee1be8070f6ce4bcfd8bfeb5714799170ff689a8201e7b1f9f48e3b2db06"
# The two annotations normalize to identical bytes with LF endings.
LABELS = "99b84aceb12d57b29c14985a574e33c5e2342ad787fea95088485f3fbe481d5b"


def mark(tokens, label):
    if not label:
        raise ValueError("Unresolved sentence")
    owner, kind, head = label
    if (kind not in ("now", "limit") or owner == head or
            any(not name.isalpha() or tokens.count(name) != 1 for name in (owner, head)) or
            sum(t.isdecimal() for t in tokens) != 1):
        raise ValueError("Invalid person, quantity or noun")
    return verbs.Frame(kind, tokens.index(owner)+1, tokens.index(head)+1, 0, 0)


def controls(tokens):
    start, = [i for i, word in enumerate(tokens, 1) if word.isdecimal()]
    positions = [i for i, word in enumerate(tokens, 1) if word.isalpha()]
    return dict(first=next((i for i in positions if i > start), None),
                last=positions[-1] if positions else None)


def hits(flags):
    if not flags or len(flags) % 2:
        raise ValueError("Incomplete pairs")
    return dict(right=sum(flags), both=sum(a and b for a, b in zip(flags[::2], flags[1::2], strict=True)),
                codes="".join("+" if flag else "-" for flag in flags))


def assess(lines, readings, vocab):
    result = {}
    for group, start in (("kind", 0), ("head", 16), ("all", 0)):
        sub = slice(start, start+16 if group != "all" else None)
        examples = lines[sub]
        paired = frame_inputs.collisions(examples, vocab, paired=True)
        baselines = {name: hits([controls(tokens)[name] == frame.box for tokens, frame in examples])
                     for name in ("first", "last")}
        methods = {}
        for name, values in readings.items():
            pairs = list(zip(values[sub], (f for _, f in examples), strict=True))
            methods[name] = dict(exact=hits([p == f for p, f in pairs]),
                                 head=hits([p.box == f.box for p, f in pairs]),
                                 act=hits([p.act == f.act for p, f in pairs]),
                                 owner=hits([p.owner == f.owner for p, f in pairs]),
                                 split=sum(None in astuple(p) for p, _ in pairs))
        result[group] = dict(encoded=paired, head_controls=baselines, methods=methods)
    return result


def panel(models):
    readers = initial_facts.model.qualify_files(models)
    return observer_vote.qualify_panels(readers, verbs.fit.ARM, acts=verbs.fit.ACTS, reading=verbs.Frame)["words"][1]


def offset(tokens, frame):
    amount, = [i for i, word in enumerate(tokens, 1) if word.isdecimal()]
    return frame.box - amount


def run():
    pairs = live.read("contrast_lines.json", INPUTS)
    if len(pairs) != 16 or any(len(p) != 2 for p in pairs):
        raise ValueError("Incomplete cohort")
    sentences = [s for pair in pairs for s in pair]
    inputs = [learn.tokenize(s) for s in sentences]
    panels = {"original": panel(verbs.load())}
    panels.update({name: panel(initial_facts.load(name)) for name in initial_facts.PINS})
    vocab = panels["joint"].vocab
    if any(c.vocab != vocab or c.arm != "words" for c in panels.values()):
        raise ValueError("Mismatched inputs")
    parity = {name: observer_vote.compare(c, sentences) for name, c in panels.items()}
    readings = {name: [c(t) for t in inputs] for name, c in panels.items()}
    a, b = (live.read("contrast_"+name+".json", LABELS) for name in ("first", "second"))
    if a != b:
        raise ValueError("Annotators disagree")
    lines = [(t, mark(t, label)) for t, label in zip(inputs, a, strict=True)]
    checks = []
    for i in range(0, len(lines), 2):
        first, second = lines[i:i+2]
        x, y = a[i:i+2]
        checks.append(dict(owner=x[0] == y[0], amount=[t for t in first[0] if t.isdecimal()] ==
                           [t for t in second[0] if t.isdecimal()], length=len(first[0]) == len(second[0]),
                           changed_act=x[1] != y[1], same_noun=x[2] == y[2],
                           moved=first[1].box != second[1].box, offset_changed=offset(*first) != offset(*second)))
    return dict(inputs=INPUTS, labels=LABELS, agreement=len(a), pairs=checks, parity=parity,
                groups=assess(lines, readings, vocab))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
