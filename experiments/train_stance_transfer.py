"""Distill the parent on ordinary replay and control which parameters adapt. ADR 0053."""

import argparse
from copy import deepcopy
import json
from time import perf_counter

import torch
from torch.nn import functional as F

from edit_trial import digest
from owner_reader import CLASSES, SEEDS
from scope_reader import DIRECTORY as PARENT, load as parent
from stance_reader import DIRECTORY, TRANSFER, metadata
from train_stance import ROOT, STEPS, batches, contrast, dataset, label_loss

ROWS = tuple(CLASSES.index((act, "individual", "direct")) for act in ("assert", "deny", "uncertain"))
HISTORY = ROOT/"stance_history.json"


def divergence(student, teacher):
    """KL(teacher || student) at T=2 on labels or positions. Average over cases and heads."""
    loss = F.kl_div((student/2).log_softmax(1), (teacher/2).softmax(1), reduction="none")
    return 4*loss.sum(1).mean()


def loss(student, teacher, y):
    logits, links = student
    intent, addresses = teacher
    n = len(intent)
    preserve = divergence(logits[:n], intent) + divergence(links[:n], addresses)
    pos = y[n:, 1:]
    supervised = label_loss(logits[n:], y[n:, 0], coarse=False)
    supervised += F.cross_entropy(links[n:], pos, reduction="sum") / pos.ne(-100).sum().clamp_min(1)
    return .75*preserve + .25*supervised


def verify_isolation(old, new):
    changed = 0
    for key, before in old.state_dict().items():
        after = new.state_dict()[key].clone()
        if key in ("intent.2.weight", "intent.2.bias"):
            after[list(ROWS)] = before[list(ROWS)]
            changed += before[list(ROWS)].numel()
        if not torch.equal(after.contiguous().view(torch.uint8), before.contiguous().view(torch.uint8)):
            raise AssertionError(f"Unexpected change to {key}")
    if changed != 195:
        raise AssertionError("Unexpected size of the isolated readout")


def fit(old, arm, seed, tensors, count, groups, *, steps=STEPS):
    if arm not in TRANSFER:
        raise ValueError("Unknown adaptation")
    device = tensors[0].device
    torch.manual_seed(seed)
    net = deepcopy(old).to(device).train()
    teacher = deepcopy(old).to(device).eval().requires_grad_(False)
    isolated = arm == "isolated"
    if isolated:
        net.requires_grad_(False)
        net.intent[-1].requires_grad_(True)
    params = [p for p in net.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=.0006)
    frozen = [i for i in range(net.intent[-1].out_features) if i not in ROWS]
    for idx in batches(seed, count, groups, steps=steps).to(device):
        x, suffix, caps, y = (a[idx] for a in tensors)
        target = teacher(x[:192], suffix[:192], caps[:192])
        value = loss(net(x, suffix, caps), target, y)
        opt.zero_grad(set_to_none=True)
        value.backward()
        if isolated:
            for p in params:
                p.grad[frozen] = 0
        torch.nn.utils.clip_grad_norm_(params, 2.)
        opt.step()
        if isolated:
            # AdamW decays weights even with zero gradients.
            with torch.no_grad():
                for p, q in zip(params, teacher.intent[-1].parameters(), strict=True):
                    p[frozen] = q[frozen]
    net = net.cpu().eval()
    if isolated:
        verify_isolation(old, net)
    if not all(torch.isfinite(p).all() for p in net.parameters()):
        raise ValueError("Nonfinite weights")
    return net


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    if any((DIRECTORY/f"{arm}-{s}.pt").exists() for arm in TRANSFER for s in SEEDS):
        raise FileExistsError("Keep existing fits. Reproduce in a fresh checkout.")
    hashes = json.loads(HISTORY.read_bytes())["hashes"]
    for s in SEEDS:
        path = PARENT/f"full-{s}.pt"
        if digest(path) != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError("Changed parent")
    parents = {s: parent(PARENT, "full", s) for s in SEEDS}
    vocab = parents[SEEDS[0]].vocab
    if any(m.vocab != vocab for m in parents.values()):
        raise ValueError("Different parent vocabularies")
    _, replay = dataset(vocab)
    groups = contrast(vocab, replay)
    rows = [(*k, y) for k, y in replay.items()] + [r for g in groups for r in g]
    tensors = [torch.tensor(a, device=args.device) for a in zip(*rows, strict=True)]
    count = len(replay)
    del rows, replay
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in TRANSFER:
        for seed in SEEDS:
            model = fit(parents[seed], arm, seed, tensors, count, len(groups))
            with (DIRECTORY/f"{arm}-{seed}.pt").open("xb") as f:
                torch.save(dict(**metadata(arm, seed), vocab=vocab, state=model.state_dict()), f)
            print(arm, seed, round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
