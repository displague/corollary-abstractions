"""ADR 0150. Compare frozen readers to explicit links before reading keys."""
from dataclasses import asdict, dataclass
from itertools import permutations, product
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from owner_choice import plain
import people_capture
import people_chat
import people_fit
from portion_capture import pinned
from portion_fit import digest, encode
from quantity_literals import NUM
import role_derivations


HERE = Path(__file__).resolve().parent
INPUT = "8ae40fd68f7467bcf5f47ed431d4e35a5b5ebdd5c36149a4388d32bad56d088e"
ARMS = ("position", "repeat", "prefix", "wordnet", "linked")


@dataclass(frozen=True, order=True)
class PathCost:
    cost: int
    word: str
    mention: int
    first: int
    again: int
    amount: int
    evidence: tuple


def bridges(seq, mode, lexicon, people=None):
    """An earlier word can support a later occurrence or a related form."""
    if mode == "position":
        return []
    paths = []
    for i, word in enumerate(seq):
        if len(word) < 3 or not word.isalpha():
            continue
        for j in range(i+1, len(seq)):
            role = seq[j]
            if not role.isalpha() or people is not None and role not in people:
                continue
            if role == word:
                evidence = ("identical",)
            elif mode == "prefix" and len(word) >= 4 and word[:4] == role[:4]:
                evidence = ("prefix",)
            elif mode in ("wordnet", "linked") and (word, role) in lexicon:
                evidence = lexicon[word, role]
            else:
                continue
            paths.append((i, j, evidence))
    return paths


def matcher(seq, names, mode, lexicon, people=None):
    """Two different owners. Resolve only a unique minimum over assignments."""
    if mode not in ARMS:
        raise ValueError("Unknown matching method")
    amounts = [i for i, token in enumerate(seq) if token == NUM]
    if len(amounts) != 2:
        raise ValueError("Expected two literal positions")
    arcs = bridges(seq, mode, lexicon, people)
    direct, linked = {}, {}
    for name, slot in zip(names, people_fit.SLOTS):
        positions = [i for i, token in enumerate(seq) if token == slot]
        for n in amounts:
            m = min(positions, key=lambda p: abs(p-n))
            direct[name, n] = PathCost(abs(m-n), "", m, -1, -1, n, ())
            options = []
            for i, j, evidence in arcs:
                m = min(positions, key=lambda p: abs(p-i))
                path = PathCost(abs(m-i)+abs(n-j), seq[i], m, i, j, n, evidence)
                options.append(path)
            linked[name, n] = options

    a, b = amounts
    via, fallback = {}, {}
    for x, y in permutations(names, 2):
        fallback[x, y] = (direct[x, a], direct[y, b])
        options = [(left.cost+right.cost, left, right)
                   for left, right in product(linked[x, a], linked[y, b])
                   if left.word != right.word and seq[left.again] != seq[right.again]
                   and len({left.first, left.again, right.first, right.again}) == 4]
        if options:
            via[x, y] = min(options)[1:]
    pool = via if via or mode == "linked" else fallback
    if not pool:
        return dict(owners=[], reason="no_pair")
    distances = {owners: sum(p.cost for p in paths) for owners, paths in pool.items()}
    best = min(distances.values())
    winners = [k for k, v in distances.items() if v == best]
    if len(winners) != 1:
        return dict(owners=[], reason="tied")
    owners, = winners
    return dict(owners=owners, reason="linked" if via else "position",
                evidence=[asdict(p) for p in pool[owners]])


def decide(row, method, policies, lexicon, people=None):
    view = method if method in people_fit.ARMS else "ordered"
    seq, names = people_fit.anonymize(row["text"], row["source"], row["output"], view)
    if not seq or seq.count(NUM) != 2:
        return dict(owners=[], reason="tokenization", representation=None)
    if method in ARMS:
        result = matcher(seq, names, method, lexicon, people)
        features = [(i, w) for i, w in enumerate(seq) if w == NUM or w in people_fit.SLOTS]
        return dict(**result, representation=digest((features, bridges(seq, method, lexicon, people))))
    panel = policies[method].panel
    ids = encode(seq, panel.models[0].vocab, "ordered")
    read = people_chat.resolve(panel(seq), tuple("named:"+name for name in names))
    owners = [k.removeprefix("named:") for k in read.links if k.startswith("named:")]
    if read.action != "allocate" or len(set(owners)) != 2:
        owners = []
    return dict(owners=owners, reason=read.action, links=read.links, representation=digest(ids))


def earlier():
    old = people_capture.schedules()["blind"]
    from people_score import labels, opening
    rows = []
    # Use the already opened units. The new schedule has a separate writer.
    keys, _ = labels(old)
    indices = {tuple(h[:2]): i for i, h in enumerate(old)}
    for (_, second), i in indices.items():
        p = opening(old[i], keys[i])
        rows.append(dict(text=second, source=p.text.unit(p.source), output=p.text.unit(p.target)))
    return rows


def schedule():
    rows = pinned(HERE/"links_blind.json", INPUT)
    if len(rows) != 56 or any(set(r) != {"text", "source", "output"} for r in rows):
        raise ValueError("Different independent schedule")
    return rows


def run(rows=None, *, inputs=INPUT, typed=False):
    if rows is None:
        rows = schedule()
    old = earlier()
    start = perf_counter_ns()
    lexicon, people = role_derivations.typed() if typed else (role_derivations.index(), None)
    indexed = perf_counter_ns()
    policies = people_capture.policies()
    ready = perf_counter_ns()
    methods = (*people_fit.ARMS, *ARMS)

    def score(cases, name):
        return [decide(row, name, policies, lexicon, people) for row in cases]

    prior = {m: score(old, m) for m in methods}
    fresh = {m: score(rows, m) for m in methods}
    times = {m: [] for m in methods}
    for i in range(6):
        for m in methods[::1 if i % 2 == 0 else -1]:
            t = perf_counter_ns()
            trial = score(rows, m)
            times[m].append((perf_counter_ns()-t)/1e6)
            if trial != fresh[m]:
                raise ValueError("Non-repeatable decision")
    return dict(inputs=inputs, previous=digest(old), fit=people_capture.FIT,
                **({"person_forms": len(people)} if typed else {}),
                edges=len(lexicon), index_ms=(indexed-start)/1e6, load_ms=(ready-indexed)/1e6,
                fresh=fresh, earlier=prior, samples_ms=times,
                median_ms={m: median(samples) for m, samples in times.items()})


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        if sys.argv[1:] not in ([], ["--typed"]):
            raise SystemExit("Expected no arguments or --typed")
        print(json.dumps(run(typed=bool(sys.argv[1:])), sort_keys=True, allow_nan=False, indent=2))
