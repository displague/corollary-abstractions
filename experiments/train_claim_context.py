"""Hold the marked reader fixed and change its supervision on reported speech."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch

from claim_examples import MARKERS, examples, simple
from claim_reader import DIRECTORY, SEEDS
from claims import KINDS, OPS
from concepts import LIMIT, tokenize
from relation_examples import _conditions
from relation_types import CONDITIONS
from train_claims import prepare, train

CONTEXT = DIRECTORY.with_name("claim-context")
UNITS = DIRECTORY.with_name("claim-units")
# Synthetic people, units and setting nouns are anonymous during training.
ANONYMOUS = MARKERS | {"vune", "sels", "sel"}

SPEECH = (
    "riva told belo", "riva said to belo", "riva explained to belo",
    "belo was told by riva", "belo heard riva say", "belo heard from riva",
    "riva replied to belo", "riva assured belo", "belo was assured by riva",
    "belo learned from riva", "riva informed belo", "riva advised belo",
    "riva wrote to belo", "belo read in a message from riva",
    "riva reminded belo", "belo was reminded by riva", "riva announced to belo",
    "belo was informed by riva", "riva said in a letter to belo",
    "belo heard riva explain", "belo listened as riva explained",
    "riva noted", "riva suggested", "riva wrote", "riva added",
)
FRAMES = {
    "assert": ("{}", "{}", "in my vune, {}", "for me, {}", "at our vune {}",
               "here is how it works. {}", "we agreed on this. {}", "around here, {}",
               "{}, at least in this game", "{} in my book", "in this case {}",
               "as i see it, {}", "in our system {}", "for this vune, {}", "to me, {}",
               "the way i sort them, {}", "i use this rule. {}"),
    "deny": ("let's drop the idea that {}", "we've stopped saying {}",
             "i'm taking back my claim that {}", "i retract the rule that {}",
             "i don't accept that {}", "i changed my mind. forget that {}",
             "scratch the rule that {}", "we've abandoned this rule: {}",
             "i reject the rule that {}", "{}, but i disagree", "don't go by this: {}",
             "please ignore the suggestion that {}", "i didn't say {}", "i dispute that {}",
             "forget what i said about whether {}", "cancel this rule: {}"),
    "uncertain": ("i'm torn about whether {}", "i might be wrong but {}",
                  "i'm not sure if {}", "i haven't decided whether {}", "i don't know if {}",
                  "i doubt that {}", "i can't say whether {}", "i'm still wondering if {}",
                  "{}, or so i think", "{}, but i'm not sure", "i'm unsure whether {}",
                  "we haven't settled whether {}", "i'm on the fence about whether {}"),
    "ask": ("can i check if {}?", "is it really true that {}?", "do you agree that {}?",
            "does that mean {}?", "could it be that {}?", "are you saying {}?",
            "{}, isn't that right?", "is that right, {}?", "do you know if {}?"),
    "assistant": ("you said earlier that {}", "you told me once that {}", "you argued that {}",
                  "you said to me that {}", "you mentioned earlier that {}",
                  "according to your last answer, {}", "in your reply you said {}",
                  "i thought you said {}", "'{}', you said", "you called this a rule: {}"),
}
STATES = {
    "empty": ("holds no pebs", "has no pebs at all", "doesn't have any pebs in it",
              "has nothing in it", "has no pebs inside", "doesn't hold a single peb"),
    "full": ("has no space for another peb", "cannot take another peb",
             "has no room for another peb", "can't take any more pebs"),
    "not_full": ("has room for another peb", "has room for more pebs",
                 "still has space for more pebs", "is not full", "isn't full"),
    "partial": ("has some pebs but isn't full", "has some pebs in it but has room for more",
                "is neither empty nor full", "isn't full but isn't empty either"),
}


def content(op, conditions, rng):
    pick = rng.choice
    if rng.random() < .4:
        return simple(op, conditions, rng)
    pred, noun = pick(conditions)
    if op in STATES and rng.random() < .65:
        pred = pick(STATES[op])
        noun = "ziv that " + pred
    article = "an" if noun.startswith("e") else "a"
    left = pick(("a ziv", "any ziv", "each ziv", "a ziv"))
    right = pick(("a dax", "a dax", "dax"))
    link = pick(("if", "when", "as long as", "whenever", "once", "if and only if"))
    verb = pick(("becomes", "counts as", "qualifies as", "gets called", "is", "is called"))
    return pick((
        f"{left} {verb} {right} {link} it {pred}",
        f"i call {left} {right} {link} it {pred}",
        f"{link} {left} {pred}, i call it {right}",
        f"{right} is {article} {noun}",
        f"{right} is what i call {article} {noun}",
        f"we use the word dax for {article} {noun}",
        f"i use dax to mean {article} {noun}",
        f"i would call {article} {noun} {right}",
        f"{article} {noun} {verb} {right}",
        f"{left} that {pred} {verb} {right}",
        f"by {right} i mean {article} {noun}",
        f"i'd label {article} {noun} as {right}",
        f"we count {left} as {right} {link} it {pred}",
    ))


def expanded(units):
    rng = Random(350)
    rows = {t: tuple(y) for t, *y in examples(paired=True)}

    def add(text, kind, op):
        tokens = tokenize(text)
        if len(tokens) > LIMIT:
            return
        slots = ("ziv", "dax", "7", "peb" if "peb" in tokens else "pebs", "riva")
        ptr = tuple(tokens.index(w) if w in tokens else -1 for w in slots)
        target = kind, op, ptr
        if rows.setdefault(tokens, target) != target:
            raise ValueError(f"Inconsistent target {text}")

    pick = rng.choice
    for op in CONDITIONS:
        table = list(_conditions(op))
        for _ in range(2400):
            clause = content(op, table, rng)
            positive = pick(FRAMES["assert"]).format(clause)
            add(positive+pick((".", "", ".")), "assert", op)
            kind = pick(("ask", "uncertain", "deny", "deny", "assistant", "report", "report"))
            if kind == "report":
                frame = pick(SPEECH)
                quote = pick(("'", '"', ""))
                lines = (f"{quote}{clause},{quote} {frame}.",
                         f"{frame}, {quote}{clause}.{quote}",
                         f"{frame} that {clause}.",
                         f"{quote}{clause}{quote} was what {frame}.")
                add(pick(lines), kind, op)
                if rng.random() < .65:
                    add(lines[0], kind, op)
                    add(lines[2], kind, op)
            else:
                line = pick(FRAMES[kind]).format(clause)
                add(line if line.endswith("?") else line+".", kind, op)
    if units:
        rng = Random(351)
        for t, (kind, _, _) in list(rows.items()):
            if kind == "assert" and {"pebs", "peb"}.intersection(t) and rng.random() < .6:
                other = tuple({"peb": "sel", "pebs": "sels"}.get(w, w) for w in t)
                rows[other] = ("other", "other", (-1,)*5)
    return [(t, *y) for t, y in rows.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    for directory in (CONTEXT, UNITS):
        rows = expanded(directory == UNITS)
        vocab, data = prepare(rows, "marked", args.device, markers=ANONYMOUS)
        print(directory.name, len(rows), len(data[0]), Counter(r[1] for r in rows), flush=True)
        directory.mkdir(exist_ok=True, parents=True)
        for seed in SEEDS:
            path = directory/f"marked-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = train("marked", seed, vocab, data)
            with path.open("xb") as out:
                torch.save(dict(version=1, seed=seed, arm="marked", vocab=vocab, kinds=KINDS,
                                ops=OPS, state=model.state_dict()), out)
            print(path.name, sum(p.numel() for p in model.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
