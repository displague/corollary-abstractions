"""Training only. Generate paired hypotheses plus unsupported requests."""

import argparse
import random
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from external_rates import KEEP, MARKS, NUM, PASS, ROLES
from source_reader import SEEDS, batch
from source_support import DIRECTORY, Support, alternatives
from train_source_reader import examples


def training():
    rng = random.Random(812)
    rows = {}
    def add(tokens, prior, label):
        key = tokens, prior
        if rows.setdefault(key, label) != label:
            raise ValueError("Conflicting training rows")

    for tokens, active, label in examples():
        prior = rng.choice(ROLES) if active else None
        add(tokens, prior, prior if label == KEEP else label)

    x, y = MARKS
    pick = rng.choice
    for _ in range(3500):
        number = pick(("quantity", "amount", "number", "total", "count", "supply", "order",
                       "budget", "batch", "allocation", "limit", "quota", "stock", "target"))
        verb = pick(("want", "use", "prepare", "have", "get", "require", "plan for", "need"))
        ask = pick((f"how many {y} should i {verb}", f"how much {y} would that give us",
                    f"what would that be in {y}", f"what is the {number} of {y}",
                    f"how many {y} does that mean", f"how many {y} can i {verb}",
                    f"could you give that in {y}", f"what is that in {y}"))
        quantity = pick((f"the {number} of {x} is {NUM}", f"our {x} {number} will be {NUM}",
                         f"we {verb} a {number} of {NUM} {x}", f"there are {NUM} of those {x}",
                         f"for the {x} we have exactly {NUM}", f"our {x} add up to {NUM}",
                         f"the {x} are limited to {NUM}", f"our {number} for {x} stands at {NUM}",
                         f"we {verb} {NUM} {x} for later", f"our {x} will reach {NUM}",
                         f"we {verb} {NUM} more of the {x}", f"we {verb} {NUM} {x}"))
        text = pick((f"{quantity} . {ask} ?", f"if {quantity} , {ask} ?",
                     f"{ask} if {quantity} ?", f"{ask} when {quantity} ?"))
        add(tuple(text.split()), pick((None, None, *ROLES)), ROLES[0])

    for _ in range(3500):
        lead = pick(("", "sorry ,", "no ,", "the plan changed .", "hang on .", "instead",
                     "i need to adjust the order .", "my mistake .", "for the next group ,"))
        verb = pick(("try", "use", "make it", "do it with", "calculate that for", "go with",
                     "do that with", "work with", "see what happens with", "put in", "say"))
        tail = pick(("", "this time", "instead", "now", "in all", "altogether", "in total", "please"))
        amount = pick((NUM, f"{NUM} {x}"))
        text = pick((f"{lead} {verb} {amount} {tail}", f"{lead} can we {verb} {amount} {tail} ?",
                     f"{lead} what if we {verb} {amount} {tail} ?", f"{lead} and {amount} {tail} ?",
                     f"{lead} the new total is {amount} {tail} ."))
        prior = pick(ROLES)
        add(tuple(text.split()), prior, prior if amount == NUM else ROLES[0])

    for _ in range(4400):
        prop = pick(("hours", "days", "minutes", "colors", "varieties", "bags", "trips",
                     "hands", "tins", "tools", "places", "employees", "workers", "boxes",
                     "kinds", "euros", "times", "steps", "sizes"))
        quality = pick(("heavy", "expensive", "large", "old", "reusable", "damaged",
                        "popular", "red", "green", "on sale", "wasted", "finished", "left over"))
        verb = pick(("manufacture", "load", "deliver", "check", "wrap", "paint", "buy",
                     "grow", "fix", "replace", "store", "divide", "organize"))
        text = pick((
            f"how many {prop} to {verb} the {y} for {NUM} {x} ?",
            f"how many {prop} would i need for {NUM} {x} and their {y} ?",
            f"how many of the {y} for {NUM} {x} were {quality} ?",
            f"how many {y} for {NUM} {x} are {quality} ?",
            f"how many {prop} are used to {verb} {NUM} {x} with {y} ?",
            f"what if {NUM} {x} and {y} are {quality} ?",
            f"can you {verb} {NUM} {x} and the {y} ?",
            f"why are the {y} for {NUM} {x} so {quality} ?",
            f"how {quality} are the {y} for {NUM} {x} ?",
            f"how many {y} should i {verb} if {NUM} {x} are {quality} ?",
            f"i want to {verb} {NUM} {prop} for {x} and {y} .",
            f"which is more {quality} , the {y} or {NUM} {x} ?",
            f"where can i {verb} {NUM} {x} with the {y} ?",
            f"how much money would i need for {NUM} {x} and {y} ?",
            f"how many {prop} should we {verb} for {NUM} {x} ?",
            f"how many {prop} for {NUM} {x} ?",
            f"how many {y} do i need for {NUM} {prop} ?",
            f"could you {verb} {NUM} {prop} ?",
        ))
        add(tuple(text.split()), pick((None, *ROLES)), PASS)
    return rows


def fit(inputs, vocab, seed):
    ids, position, previous, gold = inputs
    device = ids.device
    torch.manual_seed(seed)
    model = Support(vocab).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=.004)
    fixed = torch.tensor([vocab[w] for w in (*MARKS, NUM)], device=device)
    for _ in range(8):
        for ix in torch.randperm(len(gold), device=device).split(128):
            both = torch.stack((2*ix, 2*ix+1), dim=1).flatten()
            pair = ids[both]
            hide = torch.rand((len(ix), pair.shape[1]), device=device).repeat_interleave(2, 0) < .15
            pair = pair.masked_fill(hide & (pair != 0) & ~torch.isin(pair, fixed), 1)
            out = model(pair, position[both], previous[both])
            opt.zero_grad(set_to_none=True)
            F.cross_entropy(out, gold[ix]).backward()
            opt.step()
    return model.cpu().eval()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=DIRECTORY)
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    opts = ap.parse_args()
    opts.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    start = time.perf_counter()
    rows = training()
    vocab = {w: i for i, w in enumerate(sorted({w for t, _ in rows for w in t}), 2)}
    x = batch([entry for t, p in rows for entry in alternatives(t, p, vocab)])
    y = torch.tensor([(*ROLES, PASS).index(label) for label in rows.values()])
    inputs = tuple(t.to(opts.device) for t in (*x, y))
    print(len(rows), "training turns", len(vocab), "words", flush=True)
    for seed in SEEDS:
        path = opts.output / f"support-{seed}.pt"
        if path.exists():
            raise FileExistsError(path)
        model = fit(inputs, vocab, seed)
        with path.open("xb") as f:
            torch.save(dict(seed=seed, vocab=vocab, state=model.state_dict()), f)
        print(path.name, sum(p.numel() for p in model.parameters()),
              round(time.perf_counter()-start, 1), "seconds cumulative", flush=True)


if __name__ == "__main__":
    main()
