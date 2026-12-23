"""Train the observer experiment. The dataset is frozen before testing. See OBSERVER.md."""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
import string
import sys
from time import perf_counter

import torch
from torch.nn import functional as F

from experiments.owner_choice import learn, plain
from . import commitment, repair_chat, repair_trial, scope_fit


SOURCES = {"observer_accounts.json": "2bd131f0dfbce2374d7944714dc5796f06cdf9acd96e5f640a2df7a840815857",
           "observer_lesson.json": "cd57a1f6e1a7060ca36c69fe60a68ff455475d45e94f012bc70d1eb539853324"}
ROOT = scope_fit.ROOT
ACTS = ("assert", "report", "deny", "maybe", "edit")
ROLES = ("owner", "observer", "listener", "box")
IGNORE = -100
UNCONFIRMED = -1  # Coarse labels from older matched pairs.
EPOCHS = 24
# Manual role annotations for the opened training material, in original fact order.
NAMES = (
    "Maya Leo Nina Omar Iris Theo Ava Ben Ravi Zoe Ella Max Felix Tara Jade Sam "
    "Evan Rosa Seth Lila June Carl Amir Beth Kai Mira Liam Suki Priya Hugo Dina Paul "
    "Ezra Faye Noah Leah Kim Joel Tess Ilan Grant Pia Cora Dean Anya Dax Vera Owen "
    "Ada Finn Milo Ruby Nora Cal Arlo Mei Gina Thea Blake Sara Ivan Lucy Ruth Neil",
    "Hugo Mira Ana Victor Esme Omar Milo Ivy Kai Alma Rina Cal Zara Diego Tess Pavel "
    "Dario Lois Noor Gus Leon Clara Finn Jade Bree Isaac Evan Ada Nadia Ben Nell Sam "
    "Iris Owen Quinn Sofia Rose Amir Gemma Luis Tara Max Felix Uma Maya Joel June Ravi "
    "Walt Nina Arlo Beth Rosa Jude Seth Etta Emil Lena Theo Opal Pia Toby Dora Remy",
)


@dataclass(frozen=True)
class Example:
    text: str
    act: int
    kind: str | None
    supervised: tuple[str, ...]
    first_person: bool = False


def opened():
    for names, cohort in zip(NAMES, (repair_trial, repair_chat), strict=True):
        rows = repair_trial.read("blind", cohort.INPUTS)
        labels = repair_trial.read("keys", cohort.KEYS)
        for i, (r, key) in enumerate(zip(rows, labels, strict=True)):
            people = names.split()[2*i:2*i+2]

            def anonymize(s, owner):
                if learn.tokenize(s).count(owner) != 1:
                    raise ValueError(f"Invalid training address in {s}")
                return s.replace(owner, "{owner}", 1)

            for person, fact, q in zip(people, r["facts"], r["questions"], strict=True):
                yield Example(anonymize(fact, person), 0, key["kind"], ("owner",))
                yield Example(anonymize(q, person), IGNORE, "ask_"+key["kind"], ("owner",))
            for branch in ("a", "b"):
                target = key[branch]
                if target is None:
                    yield Example(r[branch], UNCONFIRMED, None, ())
                else:
                    raw = anonymize(r[branch], people[target]) if i >= 16 else r[branch]
                    yield Example(raw, 4, None, ("owner",))


def examples():
    for name, pin in SOURCES.items():
        raw = Path(__file__).with_name(name).read_text(encoding="utf8")
        if sha256(raw.encode()).hexdigest() != pin:
            raise ValueError("Changed observer training data")
        rows = json.loads(raw)
        if (len({r["text"] for r in rows}) != 80
                or Counter((r["act"], r["kind"]) for r in rows) !=
                {(a, k): 10 for a in ACTS[:4] for k in ("now", "limit")}):
            raise ValueError("Unbalanced observer frames")
        for row in rows:
            yield Example(row["text"], ACTS.index(row["act"]), row["kind"], ROLES,
                          name == "observer_lesson.json")
    for label, pattern in scope_fit.examples():
        raw = pattern.replace("{person}", "{owner}").replace("{place}", "{box}").replace("{items}", "{item}")
        yield Example(raw, 0 if label < 2 else IGNORE, scope_fit.LABELS[label],
                      ROLES if label != 4 else ())
    yield from opened()
    for group in commitment.OPENED:
        for yes, no in commitment.pairs(group):
            yield Example(yes, 0, None, ())
            yield Example(no, UNCONFIRMED, None, ())


def vocabulary(rows):
    counts = Counter()
    for row in rows:
        text = row.text.format(**dict.fromkeys((*ROLES, "item", "n"), ""))
        counts.update(t.lower() for t in learn.tokenize(text) if not t.isdecimal())
    words = sorted(counts, key=lambda t: (-counts[t], t))[:154]
    if len(words) != 154:
        raise ValueError("Expected a full vocabulary")
    return {w: i for i, w in enumerate(words, start=4)}


def render(row, rng):
    def word():
        return "".join(rng.choices(string.ascii_lowercase, k=8))

    names = dict(owner=word().title(), listener=word().title(), observer=word().title(),
                 box=word(), item=word()+"s", n=str(rng.randint(2, 99)))
    if row.first_person and rng.random() < .5:
        names["observer"] = "I"
    tokens = learn.tokenize(row.text.format(**names))
    positions = []
    for role in ROLES:
        if role not in row.supervised:
            positions.append(IGNORE)
        elif names[role] == "I" or "{"+role+"}" not in row.text:
            # No *named* observer or recipient. First-person observation is
            # represented by the speaker address, outside the name table.
            positions.append(0)
        else:
            positions.append(tokens.index(names[role])+1)
    if len(tokens) >= learn.WIDTH:
        raise ValueError(f"Would truncate training message {row.text}")
    return tokens, positions


def training_loss(scores, locations, acts, slots):
    # A partially labelled negative supports any of the three noncommittal
    # acts. It is not evidence specifically for a denial or for uncertainty.
    active = acts.ne(IGNORE)
    logp = scores.log_softmax(1)
    specific = logp.gather(1, acts.clamp(min=0).unsqueeze(1)).squeeze(1)
    chosen = torch.where(acts.eq(UNCONFIRMED), logp[:, 1:4].logsumexp(1), specific)
    intents = -(chosen*active).sum()/active.sum().clamp(min=1)
    pointers = F.cross_entropy(locations, slots, ignore_index=IGNORE, reduction="sum")
    return intents + 2*pointers/slots.ne(IGNORE).sum().clamp(min=1)


def fit_one(rows, vocab, seed, arm, *, renderer=render, roles=ROLES):
    rng = Random(seed)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        net = learn.Reader(vocab, arm)
        optimizer = torch.optim.AdamW(net.parameters(), lr=.006)
        for _ in range(EPOCHS):
            inputs = []
            for row in rows:
                for _ in range(3 if row.supervised == roles else 1):
                    tokens, pos = renderer(row, rng)
                    ids, flags = learn.encode(tokens, vocab, arm)
                    ids = tuple(learn.UNKNOWN if rng.random() < .08 and i >= 4 else i for i in ids)
                    inputs.append((ids, flags, row.act, pos))
            rng.shuffle(inputs)
            batch = [torch.tensor(t) for t in zip(*inputs, strict=True)]
            for i in range(0, len(inputs), 64):
                x, f, target, slots = (field[i:i+64] for field in batch)
                optimizer.zero_grad(set_to_none=True)
                loss = training_loss(*net(x, f), target, slots)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 2., error_if_nonfinite=True)
                optimizer.step()
    return net.eval().requires_grad_(False)


def fingerprint(rows):
    raw = json.dumps([vars(r) for r in rows], sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def fit(directory):
    rows = list(examples())
    return train(directory, rows, vocabulary(rows), learn.ARMS, ACTS, ROLES, render)


def train(directory, rows, vocab, arms, acts, roles, renderer):
    source = fingerprint(rows)
    directory.mkdir(parents=True, exist_ok=False)
    records = {}
    for arm in arms:
        for seed in learn.SEEDS:
            start = perf_counter()
            key = f"{arm}-{seed}"
            net = fit_one(rows, vocab, seed, arm, renderer=renderer, roles=roles)
            # Serialize only the index. A reader can supply an external
            # lookup for unknown words while keeping portable weights.
            payload = dict(arm=arm, seed=seed, acts=acts, roles=roles, vocab=dict(vocab),
                           source=source, state=net.state_dict())
            stream = BytesIO()
            torch.save(payload, stream)
            raw = stream.getvalue()
            with (directory/(key+".pt")).open("xb") as handle:
                handle.write(raw)
            records[key] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                                parameters=sum(p.numel() for p in net.parameters()),
                                seconds=round(perf_counter()-start, 4))
            print(key, records[key]["seconds"], file=sys.stderr, flush=True)
    return dict(source=source, examples=len(rows), epochs=EPOCHS, weights=records, torch=str(torch.__version__))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(fit(parser.parse_args().directory), sort_keys=True, indent=2))
