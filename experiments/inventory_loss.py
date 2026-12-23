"""Locate losses between a counted English list and a Chat answer. COUNT-COVERAGE.md."""
from collections import Counter
from hashlib import sha256
import json
from unittest.mock import patch

import torch

import counted_classes as classes
from dialogue import Chat
import expression_engine
from inventory_blind import CASES
import inventory_reader as reader
import inventory_trial
import noun_facts
import public_chat
import role_session
import whole_chat


RECEIPT = "1934f018e8788830e5693a4d9f5a4c98ea34f35e6185e9acc69b11f71f7c659a"
# Opened diagnostics only. Retain every item, even when a story
# includes an exclusion or a private definition outside this schema.
ANNOTATIONS = (
    ("fruit", "cutlery", "orange|bananas|forks|spoons"),
    ("birds", "mammals", "foxes|owls|badger|ducks"),
    ("string instruments", "woodwind instruments", "oboe|violins|flutes|cello"),
    ("flowers", "furniture", "armchair|roses|kitchen stool|tulips"),
    ("kites", "flags", "blue kites|red kites|yellow kite|green flags|red flag|blue flags"),
    ("bags", "cans", "cans of lentils|bags of rice|can of chickpeas|bags of oats"),
    ("balls", "rackets", "tennis balls|basketball|badminton rackets|beach balls|tennis rackets"),
    ("nelviks", "porvins", "amber nelvik|brass porvins|brass nelviks|amber porvins"),
    ("zorvets", "talvins", "keys|scrolls|crown|rings"),
    ("nevo", "riko", "gold knob|black knobs|lilac hinges|teal hooks"),
)


def frozen():
    raw = inventory_trial.REPORT.read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != RECEIPT:
        raise ValueError("Changed inventory baseline")
    return json.loads(raw)


def load(expected):
    models = []
    for name, seed, blind in reader.variants():
        if blind:
            continue
        path = reader.DIRECTORY/(name+".pt")
        if sha256(path.read_bytes()).hexdigest() != expected["weights"][name]["sha256"]:
            raise ValueError("Changed inventory weights")
        models.append(reader.load(path, seed, blind))
    return tuple(models)


def inspect(models, raw):
    words = reader.tokens(raw)
    if (len(raw) > 600 or not raw.isascii() or not 1 <= len(words) <= reader.WIDTH
            or sum(reader.number(w) is not None for w in words) < 2):
        return "format", None, None
    votes, admitted = [], []
    for model in models:
        good, tags = model(reader.inputs([words], model.vocab, model.blind))
        parsed = reader.decode(words, tags[0, :, :len(words)].argmax(0).tolist())
        accepted = bool(good.argmax(1).item())
        if (parsed if accepted else None) != model.predict(raw):
            raise ValueError("Audit disagrees with actual inference")
        votes.append(parsed)
        admitted.append(accepted)
    if not all(admitted):
        reason = "usability"
    elif None in votes:
        reason = "decode"
    elif not classes.agree(votes):
        reason = "disagreement"
    else:
        reason = "parsed"
    return reason, classes.agree(votes) if all(admitted) else None, classes.agree(votes)


def annotated(i, raw, heads):
    targets = ANNOTATIONS[i//2]
    category = targets[i % 2]
    words = reader.tokens(raw)
    values = []
    names = iter(targets[2].split("|"))
    for j, w in enumerate(words):
        value = reader.number(w)
        if value is None:
            continue
        part = next(names, "").split()
        if not part or tuple(part) != words[j+1:j+1+len(part)]:
            raise ValueError("Opened mention mismatch")
        term = part[0] if "of" in part else part[-1]
        values.append((value, term if heads else " ".join(part)))
    if next(names, None) is not None or category not in raw.lower():
        raise ValueError("Incomplete annotation")
    return category, tuple(values)


def outcome(proposal, index, target):
    if not proposal:
        return "no_parse"
    category, items = proposal
    if not index.known(category):
        return "unknown_class"
    if not all(index.known(item) for _, item in items):
        return "unknown_item"
    result = classes.count(proposal, index)
    if result is None:
        return "no_path"
    return "correct" if result.total == target else "wrong"


def audit(rows, models, index, expected, *, supplied=False):
    statuses = Counter()
    methods = {"normal": [], "bypass": []}
    if supplied:
        methods.update(phrases=[], heads=[])
    for i, (raw, target) in enumerate(rows):
        status, proposal, bypass = inspect(models, raw)
        statuses[status] += 1
        methods["normal"].append(outcome(proposal, index, target))
        methods["bypass"].append(outcome(bypass, index, target))
        if supplied:
            for mode in ("phrases", "heads"):
                value = annotated(i, raw, mode == "heads")
                methods[mode].append(outcome(value, index, target))
    report = {}
    for mode, values in methods.items():
        codes = "".join({"correct": "c", "wrong": "w"}.get(v, "u") for v in values)
        report[mode] = dict(stages=dict(Counter(values)), outcomes=codes)
        if supplied:
            report[mode].update(parsed_pairs=sum("no_parse" not in values[i:i+2] for i in range(0, 20, 2)),
                                both=sum(codes[i:i+2] == "cc" for i in range(0, 20, 2)))
    if report["normal"]["outcomes"] != expected["agreement"]["outcomes"][:len(rows)]:
        raise ValueError("Previous decisions changed")
    return dict(stages=dict(statuses), methods=report)


class Candidate:
    """The original inventory-only proposal. No state is written."""
    def __init__(self, models, index):
        if len(models) != 3 or len({id(m) for m in models}) != 3:
            raise ValueError("Expected three independent models")
        self.models, self.index = models, index

    def reset(self):
        pass

    def reply(self, raw):
        proposal = classes.agree(m.predict(raw) for m in self.models)
        counted = classes.count(proposal, self.index)
        if counted is not None:
            return str(counted.total), counted.explain(self.index)


def opened(candidate):
    chat = Chat(candidate=candidate)
    values = {}
    for key, raw, target in CASES:
        chat.reply("reset")
        answer = chat.reply(raw)
        value = public_chat.extract(answer)
        # There is a lawful independent answer on the arithmetic control.
        if key == "control-arithmetic":
            target = 16
        values[key] = dict(value=str(value) if value is not None else None,
                           correct=value is not None and value == target,
                           unsupported=value is not None and target is None,
                           digest=role_session._digest((answer, chat.basis)))
    return values


def run():
    prior = frozen()
    if inventory_trial.replay(reader.DIRECTORY, prior) != prior:
        raise ValueError("Changed six-reader study")
    models, index = load(prior), noun_facts.load()
    candidate = Candidate(models, index)
    return dict(prior=RECEIPT, public=audit(public_chat.cases("object_counting"), models,
                index, prior["public"]), independent=audit([(r, t) for _, r, t in CASES[:20]],
                models, index, prior["fresh"], supplied=True), plain=opened(None),
                through_chat=opened(candidate), expressions=expression_engine.backend(),
                retention=role_session._run(candidate, Chat, whole_chat))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("network")):
        print(json.dumps(run(), indent=2, sort_keys=True))
