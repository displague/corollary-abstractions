"""Learn an anonymous word position without teaching it any particular meaning."""

import argparse
from collections import Counter
import json
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from concepts import LIMIT
from edit_trial import digest
from gap_reader import DIRECTORY, SEEDS, Reader, encode
from owned import request
from report_vocabulary import unknown
from scope_reader import DIRECTORY as SCOPE, load as owner
from train_owners import clause, question

ROOT = DIRECTORY.parent
GROUPS = 10_000
WORD = "murns"


def group(rng):
    """Vary order and intervening context while preserving one target position."""
    pick = rng.choice
    name = pick(("Riva's ziv", "Riva's ziv", "the ziv Riva owns",
                 "the ziv that belongs to Riva", "the ziv owned by Riva"))
    fact = clause(pick, name)
    maybe = pick(("may", "might", "could"))
    value = pick(("7 pebs", "exactly 7 pebs", "7 pebs in total"))
    action = pick(("hold", "fit", "contain", "carry", "take", "store"))
    possible = pick((f"{name} {maybe} {action} {value}",
                     f"the limit of {name} {maybe} be {value}",
                     f"{value} {maybe} fit inside {name}"))
    topic = pick((possible, fact))
    extra = pick(("", "", "", "here", "at lunch", "in our notes", "after testing",
                  "in the mountains", "in the workshop", "in front of the shelves",
                  "in the crates section", "on weekends", "about the old plans", "today"))
    intro = pick(("", "", "", "well, ", "for this batch, ", "this time, ", "in my notes, ",
                  "at the mill, ", "today, ", "for the team, ", "during repairs, "))
    link = pick(("", "that ", "that ", ", "))
    first = f"Sion {WORD} {extra} {link}{topic}"
    last = pick((f"{topic}, Sion {WORD} {extra}", f"{topic}, or so Sion {WORD} {extra}",
                 f"{topic}, as Sion {WORD} {extra}", f"{topic}. that is what Sion {WORD} {extra}"))
    full = pick((first, last))
    ordinary = full.replace(WORD, pick(("says", "thinks", "suggests", "insists", "claims")))
    live = pick((f"{name} has 7 pebs in it", f"there are 7 pebs inside {name}",
                 f"I put 7 pebs in {name}", f"{name} currently contains 7 pebs"))
    # Use the very same masked verb for non-report negatives.
    activity = pick((f"Sion {WORD} {name} with 7 pebs", f"Sion {WORD} 7 pebs into {name}",
                     f"Sion {WORD} Riva a ziv with 7 pebs", f"Riva {WORD} Sion's ziv of 7 pebs",
                     f"Sion {WORD} 7 pebs from {name}", f"{name} {WORD} 7 pebs for Sion"))
    alternative = pick((f"I deny that {fact}", f"I doubt that {fact}", f"maybe {fact}",
                        f"{name} does not {action} {value}", f"I think that {fact}", possible))
    for i, text in enumerate((first, last, ordinary, live, activity, fact, alternative, question(pick, name))):
        if i > 2 and extra and rng.random() < .5:
            text = extra + ", " + text
        text = " ".join((intro + text).split()) + ("?" if i == 7 else ".")
        text = text.lower() if rng.random() < .12 else text[0].upper()+text[1:]
        t = request(text)
        if not t:
            raise ValueError(text)
        yield t, t.tokens.index(WORD) if i < 2 else LIMIT


def dataset(vocab, n=GROUPS):
    rng = Random(35791)
    data, ambiguous = {}, set()
    for _ in range(n):
        for t, y in group(rng):
            if y != LIMIT and not unknown(t, y, vocab):
                raise ValueError("Target must be an unknown word")
            key = encode(t, vocab)
            if data.setdefault(key, y) != y:
                ambiguous.add(key)
    # A masked location or time can be indistinguishable from a speaker and verb.
    for key in ambiguous:
        del data[key]
    if ambiguous:
        print("excluded ambiguous encodings", len(ambiguous), flush=True)
    return data


def fit(seed, vocab, tensors):
    torch.manual_seed(seed)
    ids, suffix, caps, y = tensors
    model = Reader(vocab).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for _ in range(7):
        for idx in torch.randperm(len(ids), device=ids.device).split(192):
            logits = model(ids[idx], suffix[idx], caps[idx])
            loss = F.cross_entropy(logits, y[idx])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    model = model.cpu().eval()
    if not all(torch.isfinite(t).all() for t in model.parameters()):
        raise ValueError("Nonfinite weights")
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    if not args.audit and any((DIRECTORY/f"gap-{s}.pt").exists() for s in SEEDS):
        raise FileExistsError("Refusing to overwrite prior fits")
    hashes = json.loads((ROOT/"lesson_trial.json").read_bytes())["hashes"]
    vocab = None
    for s in SEEDS:
        path = SCOPE/f"full-{s}.pt"
        if digest(path) != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError("Owner reader changed")
        words = owner(SCOPE, "full", s).vocab
        if vocab and vocab != words:
            raise ValueError("Different vocabularies")
        vocab = words
    data = dataset(vocab)
    print("distinct", len(data), "targets", Counter(v != LIMIT for v in data.values()), flush=True)
    if args.audit:
        return
    rows = [(*key, y) for key, y in data.items()]
    tensors = [torch.tensor(t, device=args.device) for t in zip(*rows, strict=True)]
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for s in SEEDS:
        net = fit(s, vocab, tensors)
        path = DIRECTORY/f"gap-{s}.pt"
        with path.open("xb") as f:
            torch.save(dict(version=1, seed=s, vocab=vocab, state=net.state_dict()), f)
        print(s, sum(p.numel() for p in net.parameters()), round(perf_counter()-start, 2),
              "s cumulative", flush=True)


if __name__ == "__main__":
    main()
