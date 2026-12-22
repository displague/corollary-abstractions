"""Independent admission and pointer heads over synthetic roles, ADR 0069."""

import argparse
from hashlib import sha256
from random import Random
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

from label_binding import ARMS, DIRECTORY, KINDS, ROLES, SEEDS, build, fields
from owned import request
from train_labels import BATCH, EPOCHS, OWNERS, contrast
from train_quantity_target import group


def controls(rng, statement, speaker):
    pick = rng.choice
    s = statement.rstrip(".")
    return (
        pick((f"It is false that {s}.", f"I deny that {s}.", f"It isn't true that {s}.",
              f"The following is incorrect. {s}.", f"{s}, but that figure is wrong.",
              f"No, I reject the claim that {s}.", f"I don't accept that {s}.")),
        pick((f"Maybe {s}.", f"I am unsure whether {s}.", f"Perhaps {s}.", f"I think {s}.",
              f"My guess is that {s}.", f"I suspect {s}.", f"It could be that {s}.",
              f"{s}, though I'm not sure.", f"I'm uncertain whether {s}.")),
        pick((f"Imagine {s}.", f"Suppose that {s}.", f"What if {s}?", f"Assume {s}.",
              f"Just for this example, {s}.", f"Let's pretend that {s}.",
              f"If {s}, we have room.", f"Say for now that {s}.")),
        pick((f"{speaker} says {s}.", f"{speaker} said that {s}.", f"According to {speaker}, {s}.",
              f"{speaker} tells me {s}.", f"{s}, says {speaker}.", f"{speaker} claims that {s}.",
              f"I heard from {speaker} that {s}.", f"{speaker} reported that {s}.")))


def examples(n=4800):
    # Same synthetic language as the target reader, disjoint sampling seed.
    rng = Random(69001)
    accepted = 0
    for _ in range(6*n):
        sample = contrast(rng, annotated=True)
        if not sample:
            continue
        texts, roles = sample
        speaker = rng.choice([p for p in OWNERS if p.casefold() != roles[-1]])
        extra = controls(rng, rng.choice((texts[0], texts[3])), speaker)
        rows = []
        for text, label in zip((*texts, *extra), (1, 1, 1, 1, 2, 3, 4, 5), strict=True):
            turn = request(text)
            slots = (*roles, speaker.casefold()) if label == 5 else roles
            if (not turn or len(turn.quantities) != 1 or len(set(slots)) != len(slots)
                    or any(turn.tokens.count(w) != 1 for w in slots)):
                break
            ix = tuple(turn.tokens.index(w) for w in slots)
            rows.append((turn, label, ix if label == 5 else (*ix, -1)))
        if len(rows) != 8:
            continue
        yield from rows
        # Ordinary statements, reports and edits belong to earlier readers.
        unrelated = group(rng, keep_requests=True)
        if unrelated:
            for turn in rng.sample(unrelated, 4):
                yield turn, 0, (-1,)*len(ROLES)
        accepted += 1
        if accepted == n:
            return
    raise ValueError("Too few training groups")


def arrays(vocab, english):
    examples_ = list(examples())
    x = np.asarray([fields(t, vocab, english) for t, _, _ in examples_], dtype="<i2")
    y = np.asarray([[label, *roles] for _, label, roles in examples_], dtype="<i2")
    h = sha256(x.tobytes())
    h.update(y.tobytes())
    return x, y, h.hexdigest()


def fit(net, seed, x, y, device):
    net.to(device).train()
    opt = torch.optim.AdamW((p for p in net.parameters() if p.requires_grad), lr=.003)
    rng = torch.Generator(device=device).manual_seed(seed)
    features, targets = (torch.as_tensor(a, device=device, dtype=torch.long) for a in (x, y))
    for _ in range(EPOCHS):
        for ix in torch.randperm(len(y), generator=rng, device=device).split(BATCH):
            intent, positions = net(features[ix])
            labels = targets[ix]
            role_loss = F.cross_entropy(positions, labels[:, 1:], ignore_index=-1, reduction="sum")
            loss = F.cross_entropy(intent, labels[:, 0])+role_loss/labels[:, 1:].ne(-1).sum().clamp_min(1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
            opt.step()
    net.cpu().eval()
    if not all(torch.isfinite(p).all() for p in net.parameters()):
        raise ValueError("Nonfinite binding parameters")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    ref, _ = build(DIRECTORY.parent, "frozen", SEEDS[0])
    x, y, checksum = arrays(ref.vocab, ref.english)
    print("Examples", len(y), np.bincount(y[:, 0]).tolist(), checksum, flush=True)
    print("With a capital by class", np.bincount(y[x[:, :, 4].any(1), 0], minlength=len(KINDS)).tolist(),
          flush=True)
    if args.audit:
        return
    DIRECTORY.mkdir(exist_ok=True)
    if any((DIRECTORY/f"{a}-{s}.pt").exists() for a in ARMS for s in SEEDS):
        raise FileExistsError("Refusing to overwrite binding readers")
    for arm in ARMS:
        for seed in SEEDS:
            net, parent = build(DIRECTORY.parent, arm, seed)
            if (net.vocab, net.english) != (ref.vocab, ref.english):
                raise ValueError("Changed dictionary")
            before = {k: v.detach().clone() for k, v in net.named_parameters() if not v.requires_grad}
            fit(net, seed, x, y, args.device)
            if any(not torch.equal(before[k], v) for k, v in net.named_parameters() if k in before):
                raise AssertionError("Frozen parameters changed")
            path = DIRECTORY/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(version=1, arm=arm, seed=seed, parent=parent, state=net.state_dict(),
                                roles=ROLES, kinds=KINDS, examples=checksum), f)
            print(path.name, sum(p.numel() for p in net.parameters() if p.requires_grad),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
