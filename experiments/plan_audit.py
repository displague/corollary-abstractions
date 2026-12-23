"""Opened representation checks. Supplied noun heads are unavailable to the candidate."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import plan_score as grade
from plan_score import chat, cap, fit, pinned, HERE
from quantity_literals import Text


HEADS = "eb178ad23a31496b35f888e10e8498c50bf1517f01b97c8abfd2604c4f444e06"


@dataclass(frozen=True)
class Supplied(Text):
    units: tuple

    def unit(self, i):
        return self.units[i]


def identity(text, vocab, view):
    ids, links, _, _ = chat.model.encode(text, vocab, view)
    return tuple(ids), tuple(links)


def shape(text):
    return len(text.words), text.positions


def table_control(rows, test, vocab):
    from plan_lessons import _DOMAINS
    n = len(rows)//len(_DOMAINS)
    if n*len(_DOMAINS) != len(rows):
        raise ValueError("Unequal domains")
    result = {}
    for name, project in (("positions", shape), ("links", lambda t: identity(t, vocab, "hidden"))):
        total, by_domain = defaultdict(Counter), defaultdict(Counter)
        for i, (text, key) in enumerate(rows):
            code = project(text)
            total[code][key] += 1
            by_domain[i//n, code][key] += 1
        hits = Counter(writer_seen=0, writer_right=0)
        for i, (text, key) in enumerate(rows):
            code = project(text)
            available = total[code]-by_domain[i//n, code]
            if available:
                hits["seen"] += 1
                hits["right"] += available.most_common(1)[0][0] == key
        for text, key in test:
            counts = total.get(project(text))
            if counts:
                hits["writer_seen"] += 1
                hits["writer_right"] += counts.most_common(1)[0][0] == key
        result[name] = hits
    return result


def run():
    histories = cap.schedules()["blind"]
    keys, groups = grade.labels(histories)
    heads = pinned(HERE/"plans_heads.json", HEADS)
    panels = cap.policies()
    panel = panels["ordered"].opening
    materials, vocab, receipt = fit.materials()
    record = pinned(chat.prior.ROOT/"plan_fit.json", cap.FIT)
    if receipt != record["training"]:
        raise ValueError("Training data changed")
    texts = [chat.parse(lines[0]) for lines in histories]
    seen = [*range(48), *(group[0] for group in groups[1])]
    test = [(texts[i], keys[i]["plan"]) for i in seen]
    fresh = materials["mixed"][receipt["earlier"]:-receipt["draws"]]
    tables = table_control(fresh, test, vocab)
    overlap = {}
    for name, material in materials.items():
        if fit.data(material, vocab)[1] != record["data"][name]:
            raise ValueError("Changed training encoding")
        known = {identity(t, vocab, "full") for t, _ in material}
        views = [identity(t, vocab, "full") for t, _ in test]
        overlap[name] = dict(distinct=len(set(views)), echoes=sum(v in known for v in views))
    if len(heads) != len(histories) or any(len(h) != 3 for h in heads):
        raise ValueError("Wrong annotation shape")
    errors, states = [], Counter()
    for i in seen:
        text = texts[i]
        slots = [j for j, noun in enumerate(heads[i]) if noun != text.unit(j)]
        if slots:
            errors.append([i+1, slots])
        supplied = Supplied(text.words, text.values, tuple(heads[i]))
        old, new = panel(text), panel(supplied)
        kind = "single" if i < 48 else "opening"
        gold = keys[i]["plan"]
        states[kind+"_changed"] += old != new
        for label, guess in (("reader", old), ("supplied", new)):
            states[kind+"_"+label] += guess == gold
        if old == gold and gold[-1] != -1:
            states["bound"] += 1
            states["wrong_output"] += gold[-1] in slots
            states["wrong_source"] += next(k for k in gold[1:3] if k != gold[-1]) in slots
    return dict(heads=HEADS, inputs=len(test), tables=tables, opening_overlap=overlap,
                wrong_glosses=sum(len(v) for _, v in errors), defects=errors, states=states)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with fit.plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
