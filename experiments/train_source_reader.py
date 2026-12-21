"""Generate anonymous requests and fit the ordered and sorted controls.

Only training uses these constructions. The two roles can denote any units.
There are no test notebooks, numerical values or solutions here.
"""

import argparse
from pathlib import Path
import random
import time

import torch
from torch.nn import functional as F

from external_rates import KEEP, LABELS, MARKS, NUM, PASS, ROLES
from source_reader import DIRECTORY, SEEDS, Reader, batch, encode


def examples():
    rng = random.Random(777)
    samples = {}
    def add(text, prior, label):
        key = tuple(text.split()), prior
        if samples.setdefault(key, label) != label:
            raise ValueError("Inconsistent generated label")

    for i in (0, 1):
        x, y = MARKS[i], MARKS[1-i]
        for _ in range(2200):
            lead = rng.choice(("", "", "hey", "so", "please", "tell me", "could you tell me",
                               "i wonder", "can you work out", "this time", "actually ,",
                               "another thing ,", "let ' s say", "just checking ,"))
            # Keep only one magnitude in each training example.
            verb = rng.choice(("use", "need", "make", "get", "produce", "buy", "want",
                               "prepare", "pack", "take", "put together", "allow for"))
            ask = rng.choice(("how much", "how many", "what amount of", "what number of"))
            form = rng.choice((
                f"{ask} {y} do i need for {NUM} {x}",
                f"if i {verb} {NUM} {x} , {ask} {y} is that",
                f"{ask} {y} will {NUM} {x} take",
                f"{ask} {y} would {NUM} {x} give me",
                f"i have {NUM} {x} . {ask} {y} can we {verb}",
                f"with {NUM} {x} what does that come to in {y}",
                f"for {NUM} {x} , {ask} {y} should we {verb}",
                f"{NUM} {x} in {y}", f"{ask} {y} for {NUM} {x}",
                f"we want {NUM} {x} . will you calculate the {y}",
                f"{ask} {y} if i only have {NUM} {x}",
                f"{ask} {y} can i {verb} with {NUM} of the {x}",
                f"convert {NUM} {x} to {y}",
                f"{y} needed for a total of {NUM} {x}",
                f"if there are {NUM} {x} {ask} {y} would that require",
                f"the {x} count is {NUM} . what is the total for {y}",
                f"how about {NUM} {x}", f"what if i {verb} {NUM} {x}",
                f"what can we {verb} with {NUM} {x}", f"make it {NUM} {x}",
                f"i only have {NUM} {x} this time", f"and for {NUM} {x} instead",
                f"the {x} should be {NUM}", f"what if i have only {NUM} {x} left",
            ))
            add(f"{lead} {form} {rng.choice(('?', '?', '', '.', 'please ?'))}",
                rng.choice((True, False)), ROLES[i])
        for _ in range(1850):
            lead = rng.choice(("", "well", "i wonder", "again", "sorry", "please", "can you",
                               "could you", "just curious ,", "here is a question ,"))
            action = rng.choice(("store", "sort", "clean", "label", "deliver", "find", "divide",
                                 "sell", "order", "like", "keep", "ship", "draw", "plant"))
            form = rng.choice((
                f"can you {action} {NUM} {x}", f"i saw {NUM} {x} yesterday",
                f"where do i {action} {NUM} {x}", f"is {NUM} {x} enough",
                f"how expensive are {NUM} {x}", f"how much will {NUM} {x} cost",
                f"when can i {action} {NUM} {x}", f"why did we {action} {NUM} {x}",
                f"i had {NUM} {x} and some {y}", f"give me {NUM} ideas for {x}",
                f"can i {action} {NUM} {x} without any {y}",
                f"what color are the {NUM} {x}", f"how long to {action} {NUM} {x}",
                f"are the {NUM} {x} better than the {y}",
                f"we have {NUM} {x} but no {y}", f"tell me a story about {NUM} {y}",
                f"why are {NUM} {y} so different from {x}", f"i like {NUM} of these",
                f"what time is it in room {NUM}", f"what is {NUM} squared",
                f"describe {NUM} things", f"i own {NUM} other things",
            ))
            add(f"{lead} {form} {rng.choice(('?', '.', ''))}", rng.choice((True, False)), PASS)
    for lead in ("", "no", "sorry ,", "actually", "instead", "ok", "fine ,", "wait", "so"):
        for form in ("what about", "and for", "use", "how about", "try", "make that",
                     "i meant", "what if it was", "instead use", "can we do", "", "change it to",
                     "let ' s say", "what if i only have", "what if we need", "suppose it is"):
            for tail in ("?", "", "this time ?", "instead", "please", "now ."):
                add(f"{lead} {form} {NUM} {tail}", True, KEEP)
    return [(tokens, prior, label) for (tokens, prior), label in samples.items()]


def fit(data, vocab, seed, unordered, device):
    torch.manual_seed(seed)
    model = Reader(vocab, unordered).to(device)
    X = [a.to(device) for a in batch([encode(t, p, vocab, unordered=unordered) for t, p, _ in data])]
    y = torch.tensor([LABELS.index(label) for _, _, label in data], device=device)
    opt = torch.optim.AdamW(model.parameters(), lr=.004)
    fixed = torch.tensor([vocab[x] for x in (*MARKS, NUM)], device=device)
    for _ in range(9):
        for ix in torch.randperm(len(y), device=device).split(128):
            ids, position, prior = (t[ix] for t in X)
            drop = torch.rand(ids.shape, device=device) < .18
            ids = ids.masked_fill(drop & (ids != 0) & ~torch.isin(ids, fixed), 1)
            opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(model(ids, position, prior), y[ix])
            loss.backward()
            opt.step()
    return model.cpu().eval()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=DIRECTORY)
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    opts = ap.parse_args()
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    opts.output.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    data = examples()
    vocab = {w: i for i, w in enumerate(sorted({w for tokens, _, _ in data for w in tokens}), 2)}
    print(len(data), "rows", len(vocab), "tokens", flush=True)
    for arm in ("ordered", "sorted"):
        for seed in SEEDS:
            path = opts.output / f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = fit(data, vocab, seed, arm == "sorted", opts.device)
            with path.open("xb") as f:
                torch.save({"vocab": vocab, "state": model.state_dict(), "arm": arm, "seed": seed}, f)
            print(path.name, sum(p.numel() for p in model.parameters()),
                  round(time.perf_counter()-start, 2), "seconds cumulative", flush=True)


if __name__ == "__main__":
    main()
