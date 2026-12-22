"""ADR 0064. Independent masked training examples. No conversation files are read."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from owned import request
from quantity_target import ARMS, DIRECTORY, LABELS, SEEDS, Reader, encode
from relation_types import NUMERALS
from train_owners import clause

GROUPS = 7200
EPOCHS = 6
MARKERS = frozenset(("riva", "sion", "ziv", "pebs"))


def contrast(pick, subject):
    """Two roles can trade places without changing the collection of words."""
    limit = pick(("capacity", "maximum", "limit", "full capacity", "maximum load",
                  "maximum number", "size limit", "allowed amount", "maximum possible count"))
    count = pick(("count", "current count", "present load", "number inside", "current contents",
                  "actual number inside", "count today", "current amount", "quantity inside"))
    form = pick((
        "for {s}, the {x}, not the {y}, is 7 pebs",
        "the {x} of {s} is 7 pebs, not the {y}",
        "7 pebs is the {x} of {s}, not the {y}",
        "the {x} for {s}, rather than the {y}, is 7 pebs",
        "on {s} I meant the {x}, not the {y}, is 7 pebs",
        "my figure of 7 pebs for {s} refers to the {x}, not the {y}",
        "for {s} it is not the {y} but the {x} that is 7 pebs",
        "I meant the {x} instead of the {y} when I said 7 pebs for {s}",
        "I am correcting the {x} of {s} to 7 pebs, leaving the {y} unchanged",
        "I am not changing the {y} of {s}, the {x} is 7 pebs",
        "leave the {y} of {s} alone, the {x} is 7 pebs",
        "for {s}, the {y} is unchanged but the {x} should read 7 pebs",
        "I know the {x} of {s} is 7 pebs but I do not know the {y}",
        "I don't know the {y} of {s}, but the {x} is 7 pebs",
    ))
    return (form.format(s=subject, x=limit, y=count), form.format(s=subject, x=count, y=limit))


def descriptions(pick, s):
    value = pick(("7 pebs", "exactly 7 pebs", "7 pebs at most", "7 pebs in total"))
    size = pick(("limit", "capacity", "maximum capacity", "maximum", "maximum load"))
    fact = pick((clause(pick, s), f"the {size} for {s} is {value}",
                 f"{s} has a {size} of {value}", f"{value} fit in {s} when full",
                 f"it takes {value} to fill {s}", f"at full capacity, {s} holds {value}",
                 f"{s} can hold {value}", f"the actual {size} of {s} is {value}",
                 f"the most that will fit in {s} is {value}", f"{s} holds {value} when full",
                 f"{s} holds a maximum of 7 pebs", f"{s} is full with {value}"))
    now = pick(("now", "today", "at present", "at the moment", "currently", "right now",
                "this time", "at the last check", "so far", "as of today"))
    verb = pick(("contains", "is carrying", "is holding", "holds", "has", "carries"))
    see = pick(("I counted", "I see", "there are", "I have counted", "I count",
                "I put", "I found", "we saw", "we have", "I can see"))
    observed = pick((f"{s} {verb} 7 pebs {now}", f"{now} {s} {verb} 7 pebs",
                     f"{see} 7 pebs in {s}", f"{see} 7 pebs inside {s} {now}",
                     f"{now} {see} 7 pebs in {s}", f"{s} has 7 pebs inside",
                     f"7 pebs are sitting in {s}", f"the current count for {s} is 7 pebs",
                     f"{s} {verb} exactly 7 pebs {now}", f"{s} {now} {verb} 7 pebs",
                     f"there are 7 pebs left in {s}", f"I have 7 pebs in {s} {now}",
                     f"the contents of {s} total 7 pebs", f"the count in {s} is 7 pebs",
                     f"we loaded 7 pebs into {s}", f"7 pebs are in {s} {now}"))
    return fact, observed


def group(rng, *, keep_requests=False):
    pick = rng.choice
    s = pick(("Riva's ziv", "Riva's ziv", "Riva's ziv", "Riva's ziv", "the ziv Riva owns",
              "the ziv belonging to Riva", "the ziv of Riva", "the ziv owned by Riva"))
    fact, observed = descriptions(pick, s)
    denied = pick((f"it isn't true that {fact}", f"it is false that {fact}", f"I deny that {fact}",
                   f"the limit for {s} isn't 7 pebs", f"{s} cannot hold 7 pebs",
                   f"the capacity of {s} is not 7 pebs", f"{s} doesn't hold 7 pebs",
                   f"I reject the idea that {fact}", f"the statement that {fact} is wrong",
                   f"7 pebs is not the maximum for {s}", f"it would be wrong to say {fact}",
                   f"I disagree that {fact}", f"{s} does not have a limit of 7 pebs",
                   f"I take back my claim that {fact}", f"the claim that {fact} is incorrect"))
    tentative = pick((f"I think {fact}", f"I am not sure whether {fact}", f"maybe {fact}",
                      f"I don't know if {fact}", f"perhaps {fact}", f"it is unclear if {fact}",
                      f"{s} might hold 7 pebs", f"the capacity of {s} may be 7 pebs",
                      f"I suspect {fact}", f"{fact}, but I am not sure", f"I wonder if {fact}",
                      f"it's possible that {fact}", f"I'm unsure whether {fact}"))
    supposed = pick((f"suppose {fact}", f"assume for now that {fact}", f"imagine that {fact}",
                     f"let's pretend {fact}", f"what if {fact}", f"in this example assume {fact}",
                     f"just for this case, let's say {fact}", f"hypothetically, {fact}",
                     f"if {fact}, we can continue", f"if {fact}, what would happen",
                     f"for the sake of argument suppose {fact}", f"if {fact}, we have room"))
    verb = pick(("says", "thinks", "claims", "insists", "suggests", "said", "told me"))
    report = pick((f"Sion {verb} that {fact}", f"{fact}, Sion {verb}", f"according to Sion, {fact}",
                   f"Sion {verb} {fact}", f"{fact}, or so Sion {verb}"))
    shared = pick(("", "", "", "actually, ", "no, ", "sorry, ", "I meant that ",
                   "I got that wrong, ", "I was mistaken earlier, ", "wait, ", "to be clear, ",
                   "let me correct that, ", "correction, ", "after checking, ", "I was wrong, ",
                   "I need to correct myself, ", "what I should have said is that "))
    opening = pick(("", "", "", "at work, ", "here, ", "as I recall, ", "in our game, "))
    # One common lead-in is insufficient to determine what the number modifies.
    base = (fact, observed, denied, tentative, supposed, report)
    pair = contrast(pick, s)
    ordinary = descriptions(pick, s)
    texts = [opening+shared+line+"." for line in (*base, *pair, *ordinary)]
    turns = [request(text) for text in texts]
    if any(t is None or len(t.quantities) != 1 or t.tokens.count("pebs") != 1 for t in turns):
        return None
    return turns if keep_requests else [t.tokens for t in turns]


def data(groups=GROUPS):
    rng = Random(643091)
    rows = []
    for _ in range(2*groups):
        values = group(rng)
        if values:
            rows.append(values)
            if len(rows) == groups:
                break
    if len(rows) != groups:
        raise ValueError("Insufficient valid groups")
    words = {w for lines in rows for tokens in lines for w in tokens
             if w not in MARKERS and not w.isdecimal() and w not in NUMERALS}
    return rows, {w: i for i, w in enumerate(sorted(words), 3)}


def inputs(rows, vocab, arm):
    labels = (*range(len(LABELS)), 0, 1)
    for group_ in rows:
        examples = group_[:6]+(group_[8:] if arm == "plain" else group_[6:8])
        for tokens, label in zip(examples, labels, strict=True):
            yield encode(tokens, vocab, arm), label


def audit(rows, vocab, arm):
    counts, seen, conflicts = Counter(), {}, set()
    for ids, y in inputs(rows, vocab, arm):
        counts[LABELS[y]] += 1
        if seen.setdefault(ids, y) != y:
            conflicts.add(ids)
    if arm != "sorted" and conflicts:
        raise ValueError(f"Conflicting ordered examples {len(conflicts)}")
    return dict(counts=dict(counts), distinct=len(seen), conflicts=len(conflicts))


def fit(arm, seed, vocab, ids, y):
    torch.manual_seed(seed)
    model = Reader(vocab, arm).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for _ in range(EPOCHS):
        for ix in torch.randperm(len(ids), device=ids.device).split(192):
            logits = model(ids[ix])
            loss = F.cross_entropy(logits, y[ix])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    model = model.cpu().eval()
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite weights")
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    if not args.audit and any((args.output/f"{a}-{s}.pt").exists() for a in ARMS for s in SEEDS):
        raise FileExistsError("Refusing to overwrite a target checkpoint")
    start = perf_counter()
    rows, vocab = data()
    print(len(rows), "groups", len(vocab), "words", flush=True)
    for arm in ARMS:
        print(arm, audit(rows, vocab, arm), flush=True)
    if args.audit:
        return
    args.output.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        x, y = (torch.tensor(v, device=args.device) for v in zip(*inputs(rows, vocab, arm), strict=True))
        digest = sha256(x.cpu().numpy().tobytes()+y.cpu().numpy().tobytes()).hexdigest()
        for seed in SEEDS:
            model = fit(arm, seed, vocab, x, y)
            path = args.output/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(version=1, arm=arm, seed=seed, labels=LABELS, state=model.state_dict(),
                                vocab=vocab, examples=digest), f)
            print(path.name, sum(p.numel() for p in model.parameters()),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
