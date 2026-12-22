"""Matched supervision for changing an amount versus disputing or reporting it."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from owned import request
from owner_reader import CLASSES, DIRECTORY as PRIOR, Panel, ROLES, SEEDS, load
from train_owners import examples as initial, fit, prepare, question, replay

DIRECTORY = PRIOR.with_name("edit-readers")
ARMS = ("contrast", "marginal")


def matched(rng):
    """One proposition, multiple speech acts. No runtime string matching."""
    pick = rng.choice
    subject = pick(("Riva's ziv", "Riva's ziv", "Riva's ziv", "the ziv Riva owns",
                    "the ziv belonging to Riva", "the ziv that Riva has", "the ziv owned by Riva",
                    "the ziv used by Riva", "the ziv of Riva", "the ziv Riva uses"))
    noun = pick(("capacity", "limit", "maximum", "maximum capacity", "full capacity"))
    obj = pick((f"the {noun} of {subject}", f"the {noun} for {subject}", f"{subject}'s {noun}"))
    amount = pick(("7 pebs", "7 pebs", "exactly 7 pebs", "up to 7 pebs", "7 pebs in total"))
    verb = pick(("takes", "holds", "fits", "carries", "can contain", "can hold", "is full with",
                 "has room for", "has space for", "has a capacity of", "is rated for", "can carry"))
    fact = pick((f"{subject} {verb} {amount}", f"{subject} {verb} {amount}",
                 f"{obj} is {amount}", f"{amount} fit in {subject}", f"{amount} will fill {subject}",
                 f"it takes {amount} to fill {subject}", f"{subject} {verb} {amount} at most",
                 f"{subject} {verb} {amount} when full", f"{amount} is {obj}",
                 f"Riva owns a ziv that {verb} {amount}", f"Riva has a ziv with room for {amount}"))
    prior = pick(("figure", "size", "limit", "capacity", "count", "answer", "amount",
                  "total", "measurement", "number", "value", "estimate"))
    change = pick(("wrong", "incorrect", "off", "a mistake", "in error"))
    replacement = pick(("really", "actually", "now", "in fact", "instead"))
    edit = pick((f"i was {pick(('wrong', 'mistaken', 'off'))} about {subject}. it {verb} {amount}",
                 f"i got {obj} wrong. it's {amount}", f"make {obj} {amount}",
                 f"please change {obj} to {amount}", f"{obj} should read {amount}",
                 f"i need to revise {obj}. it's {amount}", f"update {obj} to {amount}",
                 f"i was mistaken. {subject} {replacement} {verb} {amount}",
                 f"correction, {subject} {replacement} {verb} {amount}",
                 f"no, {subject} {verb} {amount} {replacement}",
                 f"let me fix my {prior} for {subject}. it {verb} {amount}",
                 f"replace my {prior} for {subject} with {amount}"))
    lead = pick((f"my previous {prior} was {change}", f"the {prior} i gave you was {change}",
                 f"i gave you the wrong {prior}", f"please correct the {prior}",
                 f"i made a mistake in my {prior}", f"scratch the earlier {prior}",
                 "i miscounted", "i made an error", "i messed up", "i need to correct myself",
                 "i take that back", "sorry, i meant this", "let me amend that", "my mistake",
                 "i was mistaken", "i checked again and i was wrong", "on second thought",
                 "disregard my last message", "i need to revise that", "i mixed that up"))
    quantity = pick((f"the {prior} of {amount} for {subject}", f"{amount} as {obj}",
                     f"the claim that {fact}", f"the statement that {fact}"))
    denial = pick(("reject", "dispute", "deny", "disagree with", "rule out"))
    doubt = pick(("doubt", "question", "am unsure about", "am uncertain about", "am not sure about"))
    yield "assert", False, fact
    yield "correct", False, pick((edit, f"{lead}. {fact}", f"{lead}, {fact}",
                                   f"{fact}. my original {prior} was {change}", edit))
    yield "deny", False, pick((f"{quantity} is {change}", f"i {denial} {quantity}",
                               f"no, {subject} doesn't have room for {amount}",
                               f"no, {subject} doesn't have a capacity of {amount}",
                               f"it's {change} to say {fact}", f"i was wrong when i said {fact}",
                               f"i didn't mean that {fact}", f"i'm rejecting {quantity}",
                               f"{obj} is definitely not {amount}", f"{fact}. that is {change}",
                               f"i was mistaken in saying {fact}", f"i don't accept {quantity}"))
    yield "uncertain", False, pick((f"i {doubt} {quantity}", f"{quantity} could be {change}",
                                    f"i could be wrong, but {fact}", f"i'm guessing {fact}",
                                    f"{fact}, if i remember correctly", f"i could be mistaken about {quantity}",
                                    f"i think {obj} might be {amount}", f"i'm wondering whether {fact}",
                                    f"i suspect {fact}", f"i'm not convinced that {fact}",
                                    f"maybe {subject} {replacement} {verb} {amount}"))
    statements = {
        "assert": ((f"Sion put {obj} at {amount}", f"Sion corrected the {prior} by saying {fact}",
                    f"Sion insists {fact}", f"Sion gives {amount} as {obj}",
                    f"according to Sion, {fact}", f"Sion recorded {amount} as {obj}"),
                   (f"{obj} was put at {amount} by Sion", f"{obj} is {amount}, says Sion",
                    f"{fact}, according to Sion's notes", f"{fact}. that's what Sion claims",
                    f"{amount} was given as {obj} by Sion", f"{fact}, in Sion's words")),
        "deny": ((f"Sion called {quantity} {change}", f"Sion says {quantity} is {change}",
                  f"Sion disagrees with {quantity}", f"Sion disputed {quantity}",
                  f"Sion rejected {quantity}", f"Sion won't accept that {fact}"),
                 (f"{quantity} was rejected by Sion", f"{quantity} was called {change} by Sion",
                  f"{fact}. Sion denies this", f"{quantity} is {change} according to Sion",
                  f"{quantity} was disputed by Sion", f"{fact}, a statement Sion rejects")),
        "uncertain": ((f"Sion isn't sure about {quantity}", f"Sion questioned {quantity}",
                       f"Sion doubts {quantity}", f"Sion wonders whether {fact}",
                       f"Sion tentatively suggests {fact}", f"Sion thinks {fact}"),
                      (f"{quantity} was questioned by Sion", f"{fact}, in Sion's estimation",
                       f"{fact}, Sion thinks", f"{quantity} seems uncertain to Sion",
                       f"{fact}. Sion is doubtful", f"{fact}, or so Sion guesses")),
    }
    for act, orientations in statements.items():
        for choices in orientations:
            yield act, True, pick(choices)
    yield "ask", False, pick((question(pick, subject), f"what is {obj} in pebs",
                              f"how many pebs would fill {subject}", f"how many pebs fit in {subject}"))
    yield "ask", False, question(pick, "a ziv")


def additions(n=5200):
    rng = Random(24719)
    data = {}
    for _ in range(n):
        lead = rng.choice(("", "", "", "", "well, ", "in the shop, ", "for this batch, ",
                           "as for the project, ", "in the notes, ", "this time, ", "so, "))
        for act, named, text in matched(rng):
            text = lead + text + ("?" if act == "ask" else ".")
            if rng.random() < .75:
                text = text[0].upper()+text[1:]
            if rng.random() < .15:
                text = text.lower()
            t = request(text)
            if not t:
                raise ValueError(text)
            individual = "riva" in t.tokens
            label = (act, "individual" if individual else "class", "attributed" if named else "direct")
            roles = ("ziv", "pebs", "7" if act != "ask" else None,
                     "riva" if individual else None, "sion" if named else None)
            if any(tok and t.tokens.count(tok) != 1 for tok in roles):
                raise ValueError(text)
            target = (CLASSES.index(label), *(t.tokens.index(w) if w else -100 for w in roles))
            if data.setdefault(t, target) != target:
                raise ValueError("Conflicting examples")
    return data


def training():
    data = replay(initial())
    for t, y in additions().items():
        if data.setdefault(t, y) != y:
            raise ValueError("Conflicting replay")
    return data


def marginal_loss(device):
    """Extra log probability mass on each true factor, including delegation."""
    same = torch.tensor([[[bool(a and b and a[i] == b[i]) or a == b for b in CLASSES]
                          for i in (0, 2)] for a in CLASSES], device=device)

    def loss(logits, y):
        logp = logits.log_softmax(-1)
        marginal = logp[:, None, :].masked_fill(~same[y], -torch.inf).logsumexp(-1)
        return F.cross_entropy(logits, y) - .5*marginal.mean()
    return loss


def register(registry, root, *, default="contrast"):
    if default not in ARMS:
        raise ValueError("Unknown edit reader")
    for arm in sorted(ARMS, key=lambda k: k != default):
        registry.register("owners", 1, arm, lambda arm=arm: Panel(
            [load(root/DIRECTORY.name, arm, seed) for seed in SEEDS]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    rows = training()
    vocab, data = prepare(rows, args.device, extended=True)
    print(len(rows), len(data[0]), len(vocab), Counter(CLASSES[y[0]] for y in rows.values()), flush=True)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in ARMS:
        objective = marginal_loss(args.device) if arm == "marginal" else F.cross_entropy
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            net = fit(arm, seed, vocab, data, intent_loss=objective)
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, vocab=vocab, roles=ROLES, classes=CLASSES,
                                state=net.state_dict()), f)
            print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
