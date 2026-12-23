"""Anonymous local owner pointers. The network never receives the name table."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
from time import perf_counter

import torch
from torch import nn

import mention_ewt
import portion_fit as prior
from quantity_literals import NUM


ARMS = ("ordered", "case", "collapsed")
FORMAT = "people-actions-v1"
SLOTS = tuple(f"<name{i}>" for i in range(4))
ACTIONS = prior.ACTIONS + tuple("ask_"+s for s in SLOTS)
LINKS = prior.LINKS + SLOTS
WIDTH = prior.WIDTH
SEEDS = prior.SEEDS


class Reader(prior.Reader):
    def __init__(self, vocab):
        super().__init__(vocab)
        self.action = nn.Linear(40, len(ACTIONS))
        self.roles = nn.Linear(40, len(LINKS))


@lru_cache(maxsize=1)
def common():
    counts = Counter(w.casefold() for sentence in mention_ewt._sentences("train")
                     for w, _, tag in sentence if tag != "PROPN")
    return frozenset(w for w, n in counts.items() if n >= 2)


def anonymize(raw, source, output, arm):
    """First occurrence assigns a local index. Return its spelling separately."""
    if arm not in ARMS:
        raise ValueError("Unknown view")
    seq = prior.tokens(raw, source, output)
    words = re.findall(r"\d+|[^\W\d_]+", raw)
    if not seq or len(words) != len(seq):
        return (), ()
    excluded = () if arm == "case" else common()
    names = {}
    result = []
    for word, token in zip(words, seq, strict=True):
        if (token == word.casefold() and len(word) > 1 and word.istitle()
                and token not in excluded):
            if token not in names:
                if len(names) == len(SLOTS):
                    # Further candidates have no address and can never be selected.
                    result.append("<overflow>")
                    continue
                names[token] = SLOTS[len(names)]
            token = SLOTS[0] if arm == "collapsed" else names[token]
        result.append(token)
    return tuple(result), tuple(names)


def encode(row, arm):
    raw, source, output, action, links = row
    seq, names = anonymize(raw, source, output, arm)
    if not seq or seq.count(NUM) != len(links):
        raise ValueError(f"Unaligned labels {row!r}")
    if action.startswith("ask:"):
        action = "ask_"+SLOTS[names.index(action[4:].casefold())]
    pointers = iter(link if link in prior.LINKS else SLOTS[names.index(link.casefold())]
                    for link in links)
    roles = [LINKS.index(next(pointers)) if w == NUM else -100 for w in seq]
    return seq, ACTIONS.index(action), roles+[-100]*(WIDTH-len(seq))


def material():
    import clause_lessons
    import people_lessons
    import portion_lessons
    import query_lessons

    earlier = [*portion_lessons.lessons(), *query_lessons.lessons(), *clause_lessons.lessons()]
    added = list(people_lessons.lessons())
    lessons = earlier+added
    cases = {arm: [encode(row, arm) for row in lessons] for arm in ARMS}
    words = set(SLOTS)
    for rows in cases.values():
        counts = Counter(w for seq, _, _ in rows for w in seq)
        words.update(w for w, n in counts.items() if n >= 5)
    vocab = {w: i for i, w in enumerate(sorted(words), 2)}
    return vocab, cases, dict(previous=prior.digest(earlier), inputs=prior.digest(lessons),
                              added=len(added), ewt=mention_ewt.PINS["train"],
                              common=prior.digest(sorted(common())))


def train(folder):
    start = perf_counter()
    vocab, views, source = material()
    folder.mkdir(parents=True, exist_ok=False)
    receipt = dict(training=source, rows=len(views["ordered"]), words=len(vocab), vocab=prior.digest(vocab),
                   torch=str(torch.__version__), epochs=prior.EPOCHS, weights={}, data={})
    for arm in ARMS:
        rows, audit = prior.data(vocab, views[arm], "ordered")
        receipt["data"][arm] = audit
        for seed in SEEDS:
            name = f"{arm}-{seed}"
            t = perf_counter()
            model, initial = prior.train_model(rows, vocab, seed, reader=Reader)
            if arm != "ordered" and initial != receipt["weights"][f"ordered-{seed}"]["initial"]:
                raise ValueError("Changed starting state")
            path = folder/(name+".pt")
            with path.open("xb") as stream:
                torch.save(dict(format=FORMAT, arm=arm, seed=seed, vocab=vocab,
                                state=model.state_dict()), stream)
            raw = path.read_bytes()
            receipt["weights"][name] = dict(initial=initial, bytes=len(raw),
                parameters=sum(p.numel() for p in model.parameters()), sha256=prior.sha256(raw).hexdigest(),
                seconds=round(perf_counter()-t, 5))
            print(name, file=sys.stderr, flush=True)
    return dict(**receipt, seconds=round(perf_counter()-start, 5))


def load(folder, record):
    if (record["training"]["ewt"] != mention_ewt.PINS["train"]
            or record["training"]["common"] != prior.digest(sorted(common()))):
        raise ValueError("Different common words")
    return prior.load(folder, record, arms=ARMS, reader=Reader, version=FORMAT)


if __name__ == "__main__":
    from owner_choice import plain
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
