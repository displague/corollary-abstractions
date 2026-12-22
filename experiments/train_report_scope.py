"""Compare label-only adaptation with full updates on the same balanced reports."""

import argparse
from collections import Counter
import hashlib
import json
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from owned import request
from owner_reader import CLASSES, ROLES, SEEDS, encode, load as parent
from scope_reader import ARMS, DIRECTORY, FLAGS, SPLIT, UNCERTAIN, initialize
from train_edits import DIRECTORY as BASE, training

PARTIAL = -1
ROOT = BASE.parent
PARENT_TRIAL = ROOT/"edit_trial.json"


def additions(n=4500):
    """Cross reporting verb, modal, polarity and order on an anonymous fact."""
    rng = Random(8301)
    pick = rng.choice
    data = {}
    for _ in range(n):
        head = pick(("", "", "", "in our notes, ", "well, ", "for the project, ",
                     "at the shop, ", "here, ", "today, ", "this time, ", "for this batch, "))
        owner = pick(("Riva's ziv", "Riva's ziv", "Riva's ziv", "the ziv Riva owns",
                      "the ziv that belongs to Riva", "the ziv owned by Riva",
                      "the ziv belonging to Riva", "the ziv Riva uses"))
        action = pick(("hold", "fit", "take", "carry", "contain", "store", "accommodate"))
        value = pick(("7 pebs", "7 pebs", "up to 7 pebs", "exactly 7 pebs", "7 pebs in total"))
        tail = pick(("", "", "", " when full", " at most", " in all"))
        modal = pick(("might", "could", "may"))
        neutral = pick(("says", "said", "stated", "claims", "insists", "writes",
                        "stated", "told me", "tells me"))
        tentative = pick(("thinks", "suspects", "guesses", "thinks", "suggests", "guesses"))
        slot = pick(("{} {}", "{} that {}", "{1}, {0}", "{1}, as {0}", "{1}. that is what {0}",
                     "{1}, or so {0}", "{0} in the notes that {1}", "{0}, {1}"))
        style = rng.randrange(5)

        def proposition(aux):
            return (f"{owner} {aux} {action} {value}{tail}",
                    f"the capacity of {owner} {aux} be {value}",
                    f"{value} {aux} fit in {owner}{tail}",
                    f"{owner} {aux} have room for {value}",
                    f"{owner} {aux} {action} {value}{tail}")[style]

        definite = proposition("can")
        possible = proposition(modal)
        if style == 1:
            definite = f"the capacity of {owner} is {value}"

        def add(text, idx, named=True):
            text = head + text + "."
            if rng.random() < .8:
                text = text[0].upper()+text[1:]
            if rng.random() < .15:
                text = text.lower()
            t = request(text)
            if t is None:
                raise ValueError(text)
            words = ("ziv", "pebs", "7", "riva", "sion" if named else None)
            if any(w and t.tokens.count(w) != 1 for w in words):
                raise ValueError(text)
            y = (idx, *(t.tokens.index(w) if w else -100 for w in words))
            if data.setdefault(t, y) != y:
                raise ValueError("Conflicting reports")

        for label, (hedge, possibility) in FLAGS.items():
            speaker = "Sion " + (tentative if hedge else neutral)
            fact = possible if possibility else definite
            add(slot.format(speaker, fact), label)
            # Also put the two names in the opposite order.
            if slot.startswith("{1}"):
                add(f"{speaker} that {fact}", label)
            else:
                add(f"{fact}, {speaker}", label)
        denied = pick((f"Sion denies that {definite}", f"Sion disputes that {definite}",
                       f"{definite}, a claim Sion denies", f"Sion said {owner} cannot {action} {value}",
                       f"{owner} cannot {action} {value}, Sion says",
                       f"Sion says {owner} doesn't {action} {value}"))
        add(denied, CLASSES.index(("deny", "individual", "attributed")))
        for act, text in (("uncertain", possible), ("assert", definite),
                          ("deny", f"{owner} cannot {action} {value}"),
                          ("correct", pick(("i was wrong. ", "actually, ", "correction, ",
                                            "i had the wrong number. "))+definite)):
            add(text, CLASSES.index((act, "individual", "direct")), named=False)
    return data


def dataset(vocab):
    """Do not assign artificial subtypes to the older coarse uncertainty labels."""
    data = {}
    new = additions()
    for t, y in training().items():
        key = tuple(map(tuple, encode(t, vocab)))
        target = (PARTIAL if y[0] == UNCERTAIN else y[0], *y[1:])
        if data.setdefault(key, target) != target:
            raise ValueError("Conflicting replay after encoding")
    for t, y in new.items():
        key = tuple(map(tuple, encode(t, vocab)))
        old = data.get(key)
        if old and old != y and not (old[0] == PARTIAL and y[0] in SPLIT and old[1:] == y[1:]):
            raise ValueError(f"Contradiction after encoding {t.tokens}")
        data[key] = y
    return new, data


def label_loss(logits, targets, *, coarse):
    partial = targets == PARTIAL
    if coarse:
        mapped = torch.where(partial | (targets >= len(CLASSES)), UNCERTAIN, targets)
        return F.cross_entropy(logits, mapped)
    logp = logits.log_softmax(-1)
    exact = logp.gather(1, targets.clamp_min(0).unsqueeze(1)).squeeze(1)
    uncertain = logp[:, list(SPLIT)].logsumexp(1)
    return -torch.where(partial, uncertain, exact).mean()


def fit(old, arm, seed, data):
    ids, suffix, capitals, y = data
    net = initialize(old, arm).to(ids.device)
    torch.manual_seed(seed)
    params = [p for p in net.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=.0015)
    for _ in range(4):
        for idx in torch.randperm(len(ids), device=ids.device).split(256):
            x = ids[idx]
            x = x.masked_fill((x >= 3) & (torch.rand_like(x, dtype=torch.float) < .03), 1)
            logits, links = net(x, suffix[idx], capitals[idx])
            loss = label_loss(logits, y[idx, 0], coarse=arm == "coarse")
            if arm != "head":
                pos = y[idx, 1:]
                loss += F.cross_entropy(links, pos, reduction="sum") / pos.ne(-100).sum().clamp_min(1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 2.)
            opt.step()
    net = net.cpu().eval()
    if arm == "head":
        for k, tensor in old.state_dict().items():
            if not k.startswith("intent.") and not torch.equal(net.state_dict()[k], tensor):
                raise AssertionError("Changed frozen component")
    return net


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    hashes = json.loads(PARENT_TRIAL.read_bytes())["hashes"]
    parents = {}
    for s in SEEDS:
        path = BASE/f"contrast-{s}.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError("Parent changed")
        parents[s] = parent(BASE, "contrast", s)
    vocab = parents[SEEDS[0]].vocab
    if any(net.vocab != vocab for net in parents.values()):
        raise ValueError("Different parent vocabularies")
    new, examples = dataset(vocab)
    print("new", len(new), "combined", len(examples), "labels",
          Counter(y[0] for y in examples.values()), flush=True)
    rows = [(*key, y) for key, y in examples.items()]
    data = [torch.tensor(a, device=args.device) for a in zip(*rows, strict=True)]
    del rows, examples, new
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in ARMS:
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = fit(parents[seed], arm, seed, data)
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, roles=ROLES, classes=CLASSES,
                                flags=FLAGS, vocab=vocab, state=model.state_dict()), f)
            print(path.name, sum(p.numel() for p in model.parameters()),
                  sum(p.numel() for p in model.parameters() if p.requires_grad),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
