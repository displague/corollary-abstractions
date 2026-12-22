"""Role-swapped anonymous capacity examples. No test names or values in supervision."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from owned import request
from owner_reader import ARMS, CLASSES, DIRECTORY, ROLES, SEEDS, Reader, encode
from relation_types import NUMERALS
from train_introductions import ANONYMOUS, generate

MARKERS = ANONYMOUS | {"lori", "sora", "mero"}


def clause(pick, subject):
    amount = pick(("", "", "at most ", "exactly ", "up to ", "no more than ",
                   "a maximum of ", "a total of ")) + "7 pebs"
    form = pick(("holds", "fits", "takes", "can hold", "can take", "can fit", "can carry",
                 "stores", "accommodates", "has room for", "has space for", "tops out at",
                 "has a limit of", "has a capacity of", "is full at", "is designed for",
                 "is made to hold", "is big enough for", "maxes out at", "is capped at"))
    return pick((f"{subject} {form} {amount}", f"{subject} {form} {amount}",
                 f"the capacity of {subject} is {amount}", f"the limit for {subject} is {amount}",
                 f"{amount} fit in {subject}", f"{amount} is the limit for {subject}",
                 f"{subject} {form} {amount} when full", f"{subject} is a box for {amount}",
                 f"you can put {amount} in {subject}", f"{subject} is limited to {amount}",
                 f"there's room for {amount} in {subject}", f"{subject} {form} {amount} in all"))


def question(pick, subject):
    return pick((f"how many pebs does {subject} hold", f"how many pebs can {subject} fit",
                 f"how many pebs can {subject} hold", f"how many pebs will fit in {subject}",
                 f"what's the capacity of {subject} in pebs", f"how many pebs fit inside {subject}",
                 f"what is the limit in pebs for {subject}", f"what can {subject} hold in pebs",
                 f"what is {subject} supposed to hold in pebs", f"how many pebs go in {subject}",
                 f"how many pebs can you put in {subject}", f"what is {subject}'s limit in pebs",
                 f"what's the most pebs {subject} can hold", f"how many pebs fit in {subject}"))


def examples():
    rng = Random(7421)
    pick = rng.choice
    rows = {}

    def add(text, act=None, owned=False, reported=False):
        if rng.random() < .65:
            text = text[0].upper() + text[1:]
        if rng.random() < .20:
            text = text.lower()
        t = request(text)
        if not t:
            return
        indices = [-100]*len(ROLES)
        label = None
        if act:
            label = (act, "individual" if owned else "class", "attributed" if reported else "direct")
            tokens = ("ziv", "pebs", "7" if act != "ask" else None,
                      "riva" if owned else None, "sion" if reported else None)
            for i, token in enumerate(tokens):
                if token is not None:
                    if t.tokens.count(token) != 1:
                        raise ValueError(f"Invalid supervision {text}")
                    indices[i] = t.tokens.index(token)
        value = (CLASSES.index(label), *indices)
        if rows.setdefault(t, value) != value:
            raise ValueError(f"Conflicting supervision {text}")

    for _ in range(13500):
        owned = rng.random() < .77
        who = pick(("Riva's ziv", "Riva's ziv", "Riva's ziv", "the ziv belonging to Riva",
                    "the ziv that Riva owns", "the ziv owned by Riva", "the ziv Riva uses",
                    "the ziv Riva has", "the ziv for Riva", "the ziv that belongs to Riva",
                    "the ziv in Riva's shop", "the ziv of Riva", "the ziv on Riva's desk"))
        subject = who if owned else pick(("a ziv", "a ziv", "each ziv", "every ziv", "a typical ziv"))
        pre = pick(("", "", "", "in our shop, ", "at the durn, ", "in my game ",
                    "for the project, ", "by the way, ", "in the workshop, ", "here ",
                    "at work ", "in our notes ", "for this round, ", "in my puzzle, "))
        fact = clause(pick, subject)
        end = pick((".", ".", ".", "", "!", " at most.", " in the durn."))
        add(pre+fact+end, "assert", owned)
        if not owned:
            add(generate(rng)+".", "assert")
        adjust = pick(("actually, {}", "correction: {}", "i meant {}", "let me correct that. {}",
                       "i was wrong. {}", "sorry, {}", "wait, {}", "i got that wrong, {}",
                       "i need to correct the limit. {}", "{}, not what i said before",
                       "no, {}", "i had the wrong number. {}", "a correction, {}", "update: {}"))
        add(pre+adjust.format(fact)+".", "correct", owned)
        q = pick(("{}", "remind me, {}", "can you tell me {}", "so {}", "now, {}",
                  "do we know {}", "and {}", "please tell me {}")).format(question(pick, subject))
        add(pre+q+"?", "ask", owned)
        denied = pick(("i dispute that {}", "i never said {}", "i deny that {}", "it's false that {}",
                       "i don't agree that {}", "it isn't true that {}", "{} is wrong",
                       "i reject the claim that {}", "i disagree that {}", "it's not true that {}",
                       f"{subject} doesn't hold 7 pebs", f"{subject} cannot hold 7 pebs",
                       f"{subject} does not hold 7 pebs", f"{subject} can't fit 7 pebs",
                       f"the capacity of {subject} isn't 7 pebs"))
        unsure = pick(("i doubt {}", "i think {}", "i'm not sure if {}", "i wonder if {}",
                       "maybe {}", "perhaps {}", "i suspect {}", "it is possible that {}",
                       "i'm guessing {}", "suppose {}", "{}, but i'm not sure", "what if {}",
                       f"{subject} could hold 7 pebs", f"{subject} might fit 7 pebs",
                       f"{subject} probably holds 7 pebs", f"{subject} may hold 7 pebs"))
        add(pre+denied.format(fact)+".", "deny", owned)
        add(pre+unsure.format(fact)+".", "uncertain", owned)
        verb = pick(("says", "said", "reported", "claims", "insists", "tells me", "writes",
                     "maintains", "stated", "explains", "argues", "told us"))
        frames = {
            "assert": (f"Sion {verb} that {{}}", f"Sion {verb} {{}}", "according to Sion, {}",
                       f"{{}}, Sion {verb}", "{}, according to Sion", "{}, as Sion says",
                       "Sion's view is that {}", "{} is what Sion told me",
                       "as Sion puts it, {}", "i heard from Sion that {}", "Sion told me {}"),
            "deny": ("Sion denies that {}", "Sion rejects the claim that {}", "Sion disputes that {}",
                     "Sion says it's false that {}", "Sion disagrees that {}", "Sion denied {}",
                     "Sion says it isn't true that {}", "Sion doesn't believe that {}",
                     "{}, a claim Sion denies", "{}, but Sion disagrees", "{}, which Sion disputes",
                     "{}, an idea Sion rejects", "the claim that {} is denied by Sion",
                     "the idea that {} is disputed by Sion", "{} is what Sion denies"),
            "uncertain": ("Sion isn't sure whether {}", "Sion doubts that {}", "Sion thinks {}",
                          "Sion wonders if {}", "Sion is uncertain whether {}", "Sion suspects {}",
                          "Sion is unsure if {}", "Sion guesses {}", "Sion thinks it's possible that {}",
                          "{}, Sion guesses", "{}, but Sion isn't sure", "{}, Sion suspects",
                          "whether {} is unclear to Sion", "{} is possible according to Sion",
                          "{}, at least Sion thinks so", "the idea that {} is in doubt for Sion"),
        }
        for act, choices in frames.items():
            add(pre+pick(choices).format(fact)+".", act, owned, True)
        other = pick(("i have 7 zivs", "we put 7 pebs in each", "i filled each with 7 pebs",
                      "Riva put 7 pebs in the ziv", "a full ziv is a durn", "call an empty ziv a durn",
                      "Sion says a full ziv is a durn", "what did i tell you about a ziv",
                      "my zivs hold 7, 3 and 0 pebs", "a ziv with 7 pebs is a durn",
                      "Sion says a ziv is a durn if it holds 7 pebs", "a ziv is a durn when full",
                      "we have 7 pebs", "how many pebs are there in all", "who is Riva",
                      "we're talking about durns", "what is a ziv", "why is that", "my name is Riva"))
        add(pre+other+end)
    return rows


def replay(rows):
    from claim_examples import examples as earlier_claims
    from train_objects import examples as earlier_objects
    from owned import Request
    negative = (0,) + (-100,)*len(ROLES)
    older = {}
    for t, y in rows.items():
        label = CLASSES[y[0]]
        if label and label[1] == "class" and label[0] != "ask":
            y = negative
        older[t] = y
    rng = Random(7422)
    seen = {t.tokens for t in older}
    for collection in (earlier_claims(paired=True), earlier_objects()):
        for tokens, *_ in rng.sample(collection, min(len(collection), 32000)):
            if tokens in seen:
                continue
            caps = tuple((i == 0 and rng.random() < .65) or (w in ("riva", "belo") and rng.random() < .8)
                         for i, w in enumerate(tokens))
            quantities = tuple((i, int(w) if w.isdecimal() else NUMERALS[w])
                               for i, w in enumerate(tokens) if w.isdecimal() or w in NUMERALS)
            older[Request(tokens, quantities, caps)] = negative
    return older


def prepare(rows, device, *, extended=False):
    hidden = MARKERS | {"belo", "dax", "daxs"} if extended else MARKERS
    vocab = {w: i for i, w in enumerate(sorted({w for t in rows for w in t.tokens
             if not w.isdecimal() and w not in NUMERALS and w not in hidden}), 3)}
    data, folded = {}, {}
    for turn, target in rows.items():
        key = tuple(map(tuple, encode(turn, vocab)))
        if folded.setdefault(key[:2], target) != target:
            raise ValueError(f"Contradiction after masking {turn.tokens}")
        data[key] = target
    values = [(*key, y) for key, y in data.items()]
    return vocab, [torch.tensor(x, device=device) for x in zip(*values, strict=True)]


def fit(arm, seed, vocab, data, *, intent_loss=F.cross_entropy):
    ids, suffix, caps, y = data
    torch.manual_seed(seed)
    model = Reader(vocab, arm).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for epoch in range(8):
        for ix in torch.randperm(len(ids), device=ids.device).split(256):
            x = ids[ix]
            p = .08 if epoch < 6 else .02
            x = x.masked_fill((x >= 3) & (torch.rand_like(x, dtype=torch.float) < p), 1)
            label, links = model(x, suffix[ix], caps[ix])
            loss = intent_loss(label, y[ix, 0])
            addresses = y[ix, 1:]
            loss += F.cross_entropy(links, addresses, reduction="sum") / addresses.ne(-100).sum().clamp_min(1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--replay", action="store_true")
    opts = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    rows = examples()
    if opts.replay:
        rows = replay(rows)
    vocab, data = prepare(rows, opts.device, extended=opts.replay)
    print(len(rows), len(data[0]), len(vocab), Counter(CLASSES[y[0]] for y in rows.values()), flush=True)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in (("replay",) if opts.replay else ("folded", "cased")):
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            net = fit(arm, seed, vocab, data)
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, vocab=vocab, roles=ROLES, classes=CLASSES,
                                state=net.state_dict()), f)
            print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
