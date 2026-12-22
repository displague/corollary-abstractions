"""Independent generated introductions with varied clause order and scope."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from concepts import LIMIT, tokenize
from definition_examples import examples as earlier
from intro_reader import ARMS, DIRECTORY, SEEDS, SLOTS, Reader, encode
from object_scope_examples import examples as scope
from relation_types import NUMERALS

ANONYMOUS = {"ziv", "zivs", "peb", "pebs", "vune", "durn", "durns", "sion", "riva"}
PLACES = ("", "", "", "for our vune, ", "in my vune ", "in our vune notes, ",
          "in the durn room, ", "at the vune, ", "in our game ", "around here ",
          "for the vune project, ", "i'm sorting durns. ", "i'm getting ready for vune. ",
          "for my vune collection, ", "we're packing durns today. ", "at work, ",
          "we use small durns here. ", "at my vune club ", "in the workshop, ",
          "when we're doing vune, ", "here in sion ", "in our little shop, ")
DENY = ("i never said {}", "it isn't true that {}", "i don't agree that {}", "don't assume {}",
        "i was wrong to say {}", "i take back the idea that {}", "i didn't say {}",
        "we no longer say {}", "i reject the idea that {}", "forget the claim that {}",
        "{} is not what i meant", "i deny that {}", "it would be wrong to say {}")
ASK = ("is it true that {}?", "could you check if {}?", "are you saying {}?",
       "can you tell me whether {}?", "did i say {}?", "did someone tell you {}?",
       "do you know if {}?", "does that mean {}?", "{}, right?", "what if {}?",
       "would it make sense if {}?", "are you sure {}?", "is this right: {}?")
UNSURE = ("i'm not sure if {}", "maybe {}", "it's possible that {}", "i think {}",
          "i suspect {}", "i wonder whether {}", "i can't remember whether {}",
          "i'm guessing {}", "nobody knows whether {}", "suppose {}", "perhaps {}",
          "i'm unsure if {}", "i don't know whether {}", "{}, but i'm not certain")
REPORT = ("riva said {}", "someone told me {}", "according to riva, {}", "riva says that {}",
          "i heard that {}", "riva thinks {}", "the manual says {}", "a friend told me {}",
          "i was told {}", "you said {}", "the label reads '{}'", "'{}', riva explained",
          "{}, according to riva", "the vune says {}", "my friend riva mentioned {}",
          "riva told me that {}", "a note says {}", "the instructions say {}")


def generate(rng):
    pick = rng.choice
    thing = pick(("vune", "durn", "box", "tray", "pouch", "rack", "holder", "bag",
                  "bin", "jar", "wallet", "cup", "sleeve", "case", "tin", "carton"))
    noun = pick(("", "", "small ", "little ", "wooden ", "flat ", "special ", "durn ",
                 "large ", "vune ", "little durn ", "plastic ", "padded ")) + thing
    noun += pick(("", "", "", " we use", " in my vune", " for durns", " on the shelf"))
    vol = pick(("", "", "up to ", "at most ", "exactly ", "no more than ",
                "a maximum of ", "a total of ")) + "7 pebs"
    holds = pick(("holds", "fits", "takes", "stores", "can carry", "can hold", "can take",
                  "can fit", "has room for", "has space for", "is designed for", "is made for"))
    limit = pick((f"that {holds} {vol}", f"with room for {vol}", f"for {vol}",
                  f"with a capacity of {vol}", f"with a limit of {vol}", f"that fits {vol}",
                  f"with slots for {vol}", f"which {holds} {vol}", f"that tops out at {vol}"))
    obj = f"a {noun} {limit}"
    cap = pick((f"it {holds} {vol}", f"its capacity is {vol}", f"it'll hold {vol}",
                f"there's space for {vol} in it", f"i can fit {vol} in it",
                f"the most it can hold is {vol}", f"the limit is {vol}", f"{vol} fit inside"))
    say = pick(("i call", "we call", "let's call", "i'm calling", "we name", "i named"))
    name = pick((f"{say} this {noun} a ziv", f"the {noun} is called a ziv",
                 f"i have a {noun} called a ziv", f"our {noun} is a ziv",
                 f"there's a {noun} we call a ziv", f"a ziv is a {noun}"))
    tag = pick(("a ziv", "ziv"))
    return pick((
        f"{name}. {cap}", f"{name} and {cap}", f"{name}, and {cap}",
        f"i have a {noun}. {cap}. {say} it a ziv",
        f"i have {obj}. {say} it a ziv", f"we use {obj} and call it a ziv",
        f"i made {obj} and named it a ziv", f"{obj} is called a ziv",
        f"{obj} is what i call {tag}", f"{obj} goes by the name ziv",
        f"{say} {obj} {tag}", f"the name for {obj} is {tag}",
        f"the {noun} {limit} has a name, ziv", f"{vol} fit in a {noun} called a ziv",
        f"{vol} is the capacity of a ziv", f"the limit of {vol} applies to each ziv",
        f"the {noun} {holds} {vol}. we call it a ziv",
        f"a ziv is {obj}", f"ziv means {obj}", f"i call a {noun} a ziv. {cap}",
        f"our team uses the word ziv for {obj}", f"a ziv is my name for {obj}",
        f"i'm using ziv to mean {obj}", f"let ziv mean {obj}", f"i use {tag} for {obj}",
        f"i'll use ziv for {obj}", f"by {tag} i mean {obj}", f"a ziv {holds} {vol}",
        f"the word ziv refers to {obj}", f"a ziv, in my vune, is {obj}",
        f"i use the term ziv to describe {obj}", f"each ziv {holds} {vol}",
    ))


def examples():
    rng = Random(390)
    result = {}

    def add(t, adopt):
        if len(t) > LIMIT:
            return
        if adopt:
            if any(t.count(w) != 1 for w in ("ziv", "pebs", "7")):
                raise ValueError(f"Ambiguous supervision {t}")
            target = tuple(t.index(w) for w in ("ziv", "pebs", "7"))
        else:
            target = (-100,)*3
        if result.setdefault(t, target) != target:
            raise ValueError(f"Conflicting example {t}")

    for tokens, action, _ in (*earlier(), *scope()):
        add(tokens, action == "define")
    pick = rng.choice
    for _ in range(25000):
        fact = generate(rng)
        lead = pick(PLACES)
        tail = pick(("", "", ".", ".", " here.", " in our vune.", " at most.", "!"))
        add(tokenize(lead+fact+tail), True)
        frame = pick(pick((DENY, ASK, UNSURE, REPORT)))
        add(tokenize(lead+frame.format(fact)+("" if frame.endswith("?") else ".")), False)
        if rng.random() < .5:
            other = pick((
                "does a ziv hold 7 pebs?", "a ziv doesn't hold 7 pebs",
                "we found 7 pebs in a ziv", "i have a ziv with 7 pebs in it today",
                "each ziv might hold 7 pebs", "is a ziv a durn that holds 7 pebs?",
                "a ziv has about 7 pebs", "a ziv could fit 7 pebs",
                "i loaded 7 pebs into a ziv", "a ziv with 7 pebs is a vune",
                "i need 7 pebs for a ziv", "my ziv has 7 pebs in it",
                "a ziv is no longer a vune that holds 7 pebs",
                "i want to build a ziv for 7 pebs", "a ziv costs 7 pebs",
                "i didn't call a durn with room for 7 pebs a ziv",
                "would 7 pebs fit in a ziv?", "can a ziv fit 7 pebs?",
                "if a ziv can hold 7 pebs how many do i need?",
                "a ziv probably fits 7 pebs", "the ziv can't hold 7 pebs",
                "riva calls a box holding 7 pebs a ziv", "riva uses ziv to mean a bag for 7 pebs",
            ))
            add(tokenize(lead+other), False)
    return result


def prepare(rows, device):
    words = {w for t in rows for w in t
             if not w.isdecimal() and w not in NUMERALS and w not in ANONYMOUS}
    vocab = {w: i for i, w in enumerate(sorted(words), 3)}
    features = {}
    for tokens, target in rows.items():
        key = tuple(map(tuple, encode(tokens, vocab)))
        if features.setdefault(key, target) != target:
            raise ValueError(f"Conflicting masked supervision {tokens}")
    data = [(*key, y[0] >= 0, y) for key, y in features.items()]
    return vocab, [torch.tensor(x, device=device) for x in zip(*data, strict=True)]


def fit(arm, seed, vocab, data, *, replay=False):
    ids, suffix, repeated, labels, addresses = data
    torch.manual_seed(seed)
    model = Reader(arm, vocab).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for epoch in range(9):
        order = torch.arange(len(ids), device=ids.device)
        if replay:
            short = order[(ids != 0).sum(1) <= 11]
            order = torch.cat((order, short.repeat(3)))
        dropout = .02 if replay and epoch >= 6 else .08
        for ix in order[torch.randperm(len(order), device=ids.device)].split(256):
            x = ids[ix]
            x = x.masked_fill((x >= 3) & (torch.rand_like(x, dtype=torch.float) < dropout), 1)
            scores, links = model(x, suffix[ix], repeated[ix])
            loss = F.binary_cross_entropy_with_logits(scores, labels[ix].float())
            # Address loss is defined only for positive introductions.
            loss += F.cross_entropy(links, addresses[ix], reduction="sum") / (3*labels[ix].sum().clamp_min(1))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    rows = examples()
    vocab, data = prepare(rows, args.device)
    print(len(rows), len(data[0]), len(vocab), Counter(v[0] >= 0 for v in rows.values()), flush=True)
    directory = DIRECTORY.with_name("intro-replay") if args.replay else DIRECTORY
    directory.mkdir(exist_ok=True, parents=True)
    print("short", int(((data[0] != 0).sum(1) <= 11).sum()), flush=True)
    for arm in ARMS:
        for seed in SEEDS:
            path = directory/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            net = fit(arm, seed, vocab, data, replay=args.replay)
            with path.open("xb") as f:
                torch.save(dict(version=1, arm=arm, slots=SLOTS, seed=seed,
                                vocab=vocab, state=net.state_dict()), f)
            print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
