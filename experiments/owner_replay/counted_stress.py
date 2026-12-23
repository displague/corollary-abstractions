"""Post-score shortcuts and an independently authored second test. See COUNTED.md."""
from collections import Counter
from itertools import product
import json

import torch

from experiments.owner_choice import learn, plain
from . import contrast_score, counted_fit as fit, counted_panels, counted_score as base, counted_ud
from . import initial_facts, live, observer_vote
from .counted_panels import Roles


INPUTS = "ab1e7c40e725cd827fc95e43ab710067597e347dda886121120cf34f12b2b720"
KEY = "ac091c23322cfe08ef07f22dcd2b687d29e3a4f6ce113408227bc2f50cc9d07b"


def shortcuts(tokens, vocab):
    """Post hoc, for evaluation only. All output positions start at one."""
    ids, _ = learn.encode(tokens, vocab, "words")
    n = ids.index(learn.COUNT)
    end = len(tokens)
    first = n+1 if n < end else None
    second = n+2 if n+2 <= end else None
    unknown = second and ids[second] == learn.UNKNOWN
    answer = second if unknown else first
    alpha = second if unknown and tokens[second-1].isalpha() else first
    box = None
    for word, offset in (("s", 1), ("in", 2)):
        if word in vocab and vocab[word] in ids:
            i = ids.index(vocab[word]) + offset
            box = i if i <= end else None
            break
    return dict(second=Roles(item=second), unknown=Roles(item=answer, box=box),
                alphabetic=Roles(item=alpha, box=box))


def perturb(rows, vocab, left, right):
    out = []
    for tokens, x in rows:
        if x.item != x.n+2 or not tokens[x.item-2].isalpha():
            continue
        modifier = "trevul" + ("s" if left else "")
        item = "plemot" + ("s" if right else "")
        if {modifier, item} & (set(vocab) | set(tokens)):
            raise ValueError("Expected fresh unknown forms")
        out.append((tokens[:x.n]+(modifier, item)+tokens[x.item:], x))
    return out


def population(rows, vocab, train):
    shapes = [learn.encode(t, vocab, "words") for t, _ in rows]
    raw = [base.masked(t) for t, _ in rows]
    known = {base.masked(t) for t, _ in train}
    encoded = {learn.encode(t, vocab, "words") for t, _ in train}
    return dict(count=len(rows), unique=len(set(raw)), encoded=len(set(shapes)),
                train_overlap=sum(t in known for t in raw), encoded_overlap=sum(k in encoded for k in shapes),
                offsets=dict(sorted(Counter(str(x.item-x.n) for _, x in rows).items())))


def reports(rows, panels, old, *, paired, full):
    lines = [" ".join(t) for t, _ in rows]
    if any(tuple(learn.tokenize(s)) != t for s, (t, _) in zip(lines, rows, strict=True)):
        raise ValueError("Changed tokenization")
    vocab = panels["modified"].vocab
    predictions = {k: [reader(t) for t, _ in rows] for k, reader in panels.items()}
    parity = {k: observer_vote.compare(p, lines) for k, p in {**panels, "prior_box": old}.items()
              if isinstance(p, observer_vote.Fused)}
    predictions["prior_box"] = [Roles(item=old(t).box) for t, _ in rows]
    for name in ("first", "last", "suffix"):
        predictions[name] = [Roles(item=base.controls(t)[name]) for t, _ in rows]
    for name in ("second", "unknown", "alphabetic"):
        predictions[name] = [shortcuts(t, vocab)[name] for t, _ in rows]
    result = {}
    for name, values in predictions.items():
        roles = ()
        if name in panels:
            roles = ("n",)
            if full and name.split("-")[0] != "ewt":
                roles += ("owner", "box", "kind")
        elif full and name in ("unknown", "alphabetic"):
            roles = ("box",)
        scores = base.score(rows, values, paired=paired, roles=roles)
        if roles == ("box",):
            del scores["all"]  # this control predicts no independent act, owner or amount
        scores["no_position"] = dict(zero=sum(p.item == 0 for p in values),
                                     missing=sum(p.item is None for p in values))
        result[name] = scores
    return dict(methods=result, parity=parity)


def run(*, extra=None):
    data = base.project(live.read("counted_lines.json", base.INPUTS),
                        live.read("counted_key1.json", base.LABELS), True)
    broad = base.project(live.read("wider_lines.json", INPUTS), live.read("wider_key.json", KEY), True)
    opened = base.project(live.read("contrast_lines.json", contrast_score.INPUTS),
                          live.read("contrast_first.json", contrast_score.LABELS), False)
    train, _ = counted_ud.load("train")
    dev = [(t, Roles(item=h, n=base.amount(t))) for t, h in counted_ud.load("dev")[0]]
    panels = counted_panels.readers(followup=True)
    if extra:
        if panels.keys() & extra.keys():
            raise ValueError("Duplicate reader")
        panels.update(extra)
    vocab = panels["modified"].vocab
    old = contrast_score.panel(initial_facts.load("joint"))
    saved = json.loads((fit.fit.ROOT/"counted_score.json").read_bytes())
    groups = {}
    for name, rows in (("opened", opened), ("fresh", data), ("dev", dev), ("wider", broad)):
        result = reports(rows, panels, old, paired=name != "dev", full=name in ("fresh", "wider"))
        if name != "wider":
            for reader, previous in saved["groups"][name]["methods"].items():
                for field in ("item", "adjacent", "other"):
                    if previous[field] != result["methods"][reader][field]:
                        raise ValueError("Changed earlier reader")
        groups[name] = dict(**result, population=population(rows, vocab, train))
    stress = {}
    for left, right in product((0, 1), repeat=2):
        altered = perturb(data, vocab, left, right)
        stress[f"{left}{right}"] = reports(altered, {k: v for k, v in panels.items()
                                                    if k in (*fit.ARMS, fit.FOLLOWUP) or (extra and k in extra)}, old,
                                           paired=False, full=False)
    return dict(groups=groups, flags=stress, inputs=INPUTS, key=KEY, checks=base.fresh_checks(broad),
                followup=counted_panels.FOLLOWUP_PIN, timing=base.benchmark(broad, panels["modified"]))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
