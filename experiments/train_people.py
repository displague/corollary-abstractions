"""Fit speaker pointers on matched orders with identical training schedules (ADR 0058)."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

import concept_reader
from concepts import LIMIT
from edit_trial import digest
from owned import SpeakerInput, request
from person_reader import ARMS, DIRECTORY, SEEDS, Pointer, features, inputs
from relation_types import NUMERALS, UNREADABLE
from scope_reader import DIRECTORY as SCOPE, load as owner
from train_concepts import ROOT, speech
from train_owners import clause, question

ARCHIVE = ROOT/"data_sources/archives/coca-samples-wlp.zip"
GROUPS = 8000


def pools(archive, vocab):
    docs, _ = speech(archive)
    tags = defaultdict(Counter)
    for doc in docs:
        for token, tag in doc:
            if (token.isalpha() and token.isascii() and 3 <= len(token) <= 15
                    and token not in NUMERALS and token not in UNREADABLE
                    and token not in vocab and token not in {"ziv", "pebs"}):
                tags[token][tag] += 1
    return tuple(sorted(w for w, counts in tags.items()
                        if counts[label] >= 3 and counts[label] >= .8*counts.total())
                 for label in (b"np", b"rr"))


def group(rng, names, adverbs):
    pick = rng.choice
    persons = rng.sample(names, 3)
    if rng.random() < .30:
        persons[0] = pick(("bemak", "sudon", "wemlis", "nepyl", "lemly"))
    s, a, other = (w.capitalize() for w in persons)
    modifier = pick(adverbs)
    subject = pick((f"{a}'s ziv", f"{a}'s ziv", f"the ziv that {a} owns",
                    f"the ziv of {a}", f"the ziv owned by {a}"))
    possible = pick(("might", "could", "may"))
    topic = pick((clause(pick, subject), f"{subject} {possible} hold 7 pebs",
                  f"the limit for {subject} {possible} be 7 pebs", clause(pick, subject)))
    context = pick(("", "", f" near {other}", f" during the visit from {other}",
                    f" with {other} outside", f" as {other} listens", f" in front of {other}"))
    verb = pick(("says", "thinks", "says", "thinks", "suggests", "claims"))
    link = pick(("", "that ", "that "))
    tail = f"{verb} {link}{topic}{context}"
    prefix = pick(("", "", "", "well, ", "at work ", f"with {other} here, " if not context else ""))
    front = f"{prefix}{s} {modifier} {tail}"
    swapped = f"{prefix}{modifier} {s} {tail}"
    simple = f"{prefix}{s} {tail}"
    ending = pick((f"{topic}, {s} {verb}{context}",
                   f"{topic}, {s} {modifier} {verb}{context}",
                   f"{topic}, or so {s} {verb}{context}"))
    negative = pick((f"I doubt that {topic}", f"{s} brings {a}'s ziv with 7 pebs",
                     f"{s} has 7 pebs in {a}'s ziv", f"I deny that {topic}",
                     f"{modifier} {s} carries 7 pebs near {other}", topic, question(pick, subject)))
    people = frozenset(w for w in persons if rng.random() < .72)
    lowercase = rng.random() < .68
    cases = []
    for i, text in enumerate((front, swapped, simple, ending, negative)):
        text = (text.lower() if lowercase else text[0].upper()+text[1:])+"."
        t = request(text)
        if not t or (i < 4 and t.tokens.count(persons[0]) != 1):
            return None
        cases.append((SpeakerInput(t, people), t.tokens.index(persons[0]) if i < 4 else LIMIT))
    return cases


def examples(archive, vocab, groups=GROUPS):
    names, adverbs = pools(archive, vocab)
    if len(names) < 3 or not adverbs or set(names) & set(adverbs):
        raise ValueError("Invalid source pools")
    print("pool sizes", len(names), len(adverbs), flush=True)
    rng = Random(27183)
    rows = []
    for _ in range(groups*2):
        batch = group(rng, names, adverbs)
        if batch:
            rows.extend(batch)
            if len(rows) == groups*5:
                return rows
    raise ValueError("Insufficient complete training groups")


def key(x, vocab, english, arm):
    ids, ends, caps, people = inputs(x, vocab)
    result = (tuple(ids), bytes(ends), bytes(caps))
    if arm in ("memory", "combined"):
        result += (bytes(people),)
    if arm in ("grammar", "combined"):
        result += (tuple(concept_reader.encode(x.turn.tokens, english)[0]),)
    return result


def audit(rows, vocab, english):
    for arm in ARMS:
        seen, conflicts = {}, set()
        for x, label in rows:
            k = key(x, vocab, english, arm)
            if seen.setdefault(k, label) != label:
                conflicts.add(k)
        print(arm, "distinct", len(seen), "conflicting", len(conflicts), flush=True)


def tensors(rows, vocab, english, device):
    pairs = [(*inputs(x, vocab), *concept_reader.encode(x.turn.tokens, english), y) for x, y in rows]
    return [torch.tensor(column, device=device) for column in zip(*pairs, strict=True)]


def fit(arm, seed, vocab, data, tagged):
    ids, ends, caps, people, _, _, labels = data
    torch.manual_seed(seed)
    model = Pointer(arm, vocab).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for _ in range(6):
        for ix in torch.randperm(len(labels), device=ids.device).split(192):
            logits = model(ids[ix], ends[ix], caps[ix], people[ix], tagged[ix])
            loss = F.cross_entropy(logits, labels[ix])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    model = model.cpu().eval()
    if not all(torch.isfinite(w).all() for w in model.parameters()):
        raise ValueError("Nonfinite weights")
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    if not args.audit and any((DIRECTORY/f"{arm}-{s}.pt").exists() for s in SEEDS for arm in ARMS):
        raise FileExistsError("Refusing to overwrite an existing fit")
    root = DIRECTORY.parent
    hashes = json.loads((root/"gap_history.json").read_bytes())["hashes"]
    for seed in SEEDS:
        for path in (SCOPE/f"full-{seed}.pt", concept_reader.DIRECTORY/f"replay-{seed}.pt"):
            if digest(path) != hashes[path.relative_to(root).as_posix()]:
                raise ValueError("Changed teacher or vocabulary")
    vocab = owner(SCOPE, "full", SEEDS[0]).vocab
    english = concept_reader.load(concept_reader.DIRECTORY, "replay", SEEDS[0]).vocab
    rows = examples(args.archive, vocab)
    print("rows", len(rows), "negatives", sum(y == LIMIT for _, y in rows), flush=True)
    audit(rows, vocab, english)
    if args.audit:
        return
    data = tensors(rows, vocab, english, args.device)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for seed in SEEDS:
        source = concept_reader.DIRECTORY/f"replay-{seed}.pt"
        base = concept_reader.load(concept_reader.DIRECTORY, "replay", seed).to(args.device)
        if base.vocab != english or owner(SCOPE, "full", seed).vocab != vocab:
            raise ValueError("Vocabulary change")
        tags = torch.cat([features(base, ids, ends) for ids, ends in
                          zip(data[4].split(256), data[5].split(256), strict=True)])
        for arm in ARMS:
            net = fit(arm, seed, vocab, data, tags)
            dependency = digest(source) if arm in ("grammar", "combined") else None
            path = DIRECTORY/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(version=1, arm=arm, seed=seed, vocab=vocab, english=dependency,
                                state=net.state_dict()), f)
            print(path.name, sum(w.numel() for w in net.parameters()),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
