"""Fixed-budget continuation on replay or balanced stance groups. ADR 0052."""

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from owned import request
from owner_reader import CLASSES, SEEDS, encode
from scope_reader import DIRECTORY as PARENT, FLAGS, SPLIT, load as parent
from stance_reader import ARMS, DIRECTORY, metadata
from train_report_scope import PARTIAL, ROOT, dataset, label_loss

STEPS = 1200
GROUPS = 3600
NAMES = ("ziv", "pebs", "7", "riva", "sion")


def group(rng):
    """Construct the proposition once. All linguistic variation here is training only."""
    pick = rng.choice
    owner = pick(("Riva's ziv", "Riva's ziv", "the ziv Riva owns",
                  "the ziv owned by Riva", "the ziv that belongs to Riva"))
    limit = pick(("capacity", "limit", "maximum", "maximum capacity"))
    subject = pick((f"the {limit} of {owner}", f"the {limit} for {owner}"))
    value = pick(("7 pebs", "exactly 7 pebs", "7 pebs in total", "7 pebs"))
    verb = pick(("hold", "take", "contain", "carry", "store", "accommodate"))
    modal = pick(("might", "could", "may"))
    fact, possibility = pick((
        (f"{subject} is {value}", f"{subject} {modal} be {value}"),
        (f"{value} is {subject}", f"{value} {modal} be {subject}"),
        (f"{owner} can {verb} 7 pebs at most", f"{owner} {modal} {verb} 7 pebs at most"),
        (f"{owner} has room for {value} when full", f"{owner} {modal} have room for {value} when full"),
        (f"{value} will fill {owner}", f"{value} {modal} fill {owner}"),
        (f"{owner} has a {limit} of {value}", f"{owner} {modal} have a {limit} of {value}")))
    topic = pick(("claim", "statement", "idea"))
    good, bad, unsure = pick((("true", "false", "uncertain"), ("correct", "incorrect", "unclear"),
                              ("right", "wrong", "doubtful"), ("true", "not true", "possible")))
    sure = pick(("certain", "sure", "convinced"))
    stance = pick((
        (f"it is {good} that {fact}", f"it is {bad} that {fact}", f"it is {unsure} that {fact}"),
        (f"I am {sure} that {fact}", f"I am {sure} it is false that {fact}",
         f"I am not {sure} that {fact}"),
        (f"I agree with the {topic} that {fact}", f"I disagree with the {topic} that {fact}",
         f"I am unsure about the {topic} that {fact}"),
        (f"the {topic} that {fact} is {good}", f"the {topic} that {fact} is {bad}",
         f"the {topic} that {fact} is {unsure}"),
        (f"I confirm that {fact}", f"I deny that {fact}", f"I suspect that {fact}"),
        (f"I know that {fact}", f"I reject the {topic} that {fact}", f"I think that {fact}"),
        (f"definitely, {fact}", f"it is definitely false that {fact}", f"maybe, {fact}"),
        (f"{fact}. that is {good}", f"{fact}. that is {bad}", f"{fact}. that is {unsure}"),
        (f"{fact}, I am {sure}", f"{fact}, a {topic} I reject", f"{fact}, I guess"),
        (f"I accept the {topic} that {fact}", f"I do not accept the {topic} that {fact}",
         f"I doubt the {topic} that {fact}")))
    lead = pick(("", "", "", "here, ", "today, ", "in this case, ", "at the shop, "))
    lower = rng.random() < .1

    def row(text, idx, named):
        text = lead + text + "."
        text = text.lower() if lower else text[0].upper()+text[1:]
        t = request(text)
        if not t or any(t.tokens.count(w) != int(named or w != "sion") for w in NAMES):
            raise ValueError(text)
        return t, (idx, *(t.tokens.index(w) if w in t.tokens else -100 for w in NAMES))

    for act, text in zip(("assert", "deny", "uncertain"), stance, strict=True):
        yield row(text, CLASSES.index((act, "individual", "direct")), False)
    form = pick(("{0} that {1}", "{1}, {0}", "{1}, or so {0}", "{0} {1}"))
    firm = pick(("Sion says", "Sion said", "Sion insists", "Sion writes", "Sion stated"))
    soft = pick(("Sion thinks", "Sion guesses", "Sion suspects", "Sion believes"))
    for label, (attitude, embedded) in FLAGS.items():
        yield row(form.format(soft if attitude else firm, possibility if embedded else fact), label, True)
    rejection = pick((f"Sion denies that {fact}", f"Sion rejects the {topic} that {fact}",
                      f"the {topic} that {fact} is {bad}, Sion says", f"{fact}, a claim Sion disputes"))
    yield row(rejection, CLASSES.index(("deny", "individual", "attributed")), True)


def compatible(old, new):
    return old == new or (old[0] == PARTIAL and new[0] in SPLIT and old[1:] == new[1:])


def contrast(vocab, replay, n=GROUPS):
    rng = Random(42517)
    labels = {}
    accepted = []
    for _ in range(n):
        rows = []
        for turn, target in group(rng):
            key = tuple(map(tuple, encode(turn, vocab)))
            if not compatible(replay.get(key, target), target) or labels.setdefault(key, target) != target:
                raise ValueError(f"Inconsistent labels after encoding {turn.tokens}")
            rows.append((*key, target))
        accepted.append(rows)
    return accepted


def batches(seed, count, groups, *, steps=STEPS):
    # Isolate random draws for the common part of each batch.
    common = torch.Generator().manual_seed(seed)
    extra = torch.Generator().manual_seed(10000+seed)
    a = torch.randint(count, (steps, 192), generator=common)
    if groups:
        starts = torch.randint(groups, (steps, 8), generator=extra)
        b = (count + 8*starts[..., None] + torch.arange(8)).reshape(steps, 64)
    else:
        b = torch.randint(count, (steps, 64), generator=extra)
    return torch.cat((a, b), 1)


def fit(old, arm, seed, tensors, count, groups):
    torch.manual_seed(seed)
    net = deepcopy(old).to(tensors[0].device).train()
    opt = torch.optim.AdamW(net.parameters(), lr=.0006)
    schedule = batches(seed, count, groups if arm == "balanced" else 0)
    for idx in schedule.to(tensors[0].device):
        x, suffix, caps, y = (a[idx] for a in tensors)
        logits, links = net(x, suffix, caps)
        pos = y[:, 1:]
        loss = label_loss(logits, y[:, 0], coarse=False)
        loss += F.cross_entropy(links, pos, reduction="sum") / pos.ne(-100).sum().clamp_min(1)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
        opt.step()
    net = net.cpu().eval()
    if not all(torch.isfinite(t).all() for t in net.parameters()):
        raise ValueError("Nonfinite model")
    return net


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--audit", action="store_true", help="Check training data only.")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    if not args.audit and any((DIRECTORY/f"{a}-{s}.pt").exists() for a in ARMS for s in SEEDS):
        raise FileExistsError("Keep existing fits. Reproduce in a fresh checkout.")
    hashes = json.loads((ROOT/"report_trial.json").read_bytes())["hashes"]
    parents = {}
    for seed in SEEDS:
        path = PARENT/f"full-{seed}.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError("Changed parent")
        parents[seed] = parent(PARENT, "full", seed)
    vocab = parents[SEEDS[0]].vocab
    if any(net.vocab != vocab for net in parents.values()):
        raise ValueError("Mismatched vocabularies")
    _, replay = dataset(vocab)
    groups = contrast(vocab, replay)
    rows = [row for family in groups for row in family]
    print("replay", len(replay), "groups", len(groups), "unique new", len({r[:3] for r in rows} - replay.keys()),
          "labels", Counter(r[3][0] for r in rows), flush=True)
    if args.audit:
        return
    count = len(replay)
    rows = [(*k, y) for k, y in replay.items()] + rows
    data = [torch.tensor(a, device=args.device) for a in zip(*rows, strict=True)]
    del rows, replay
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in ARMS:
        for seed in SEEDS:
            model = fit(parents[seed], arm, seed, data, count, len(groups))
            path = DIRECTORY/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(**metadata(arm, seed), vocab=vocab, state=model.state_dict()), f)
            print(path.name, sum(p.numel() for p in model.parameters()),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
