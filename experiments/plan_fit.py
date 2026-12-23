"""Train independent complete-plan classifiers. Never load the writer or its answers."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import os
os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from owner_choice import plain
import plan_model as model
from portion_fit import digest, SEEDS
from quantity_literals import NUM, parse


ARMS = ("generated", "mixed")
EPOCHS, BATCH = 12, 128
FORMAT = "joint-plans-v1"


def real_examples():
    import role_mawps
    from turn_sources import STRICT
    raw, audit = role_mawps.dataset(strict=True)
    if audit["train_sha256"] != STRICT or digest(raw) != STRICT:
        raise ValueError("Changed screened MAWPS labels")
    rows = []
    for line, (op, i, j) in raw:
        text = parse(line)
        if model.accepts(text):
            rows.append((text, (("add", "sub", "mul", "div")[op], i, j, -1, -1)))
    return rows, STRICT


def generated():
    from quantity_examples import labeled
    import plan_lessons
    rows = []
    for line, op, target in labeled():
        if op[0] != "new":
            continue
        _, i, j, d = op
        rows.append((parse(line), ("ratio" if d >= 0 else "mul", i, j, d, target)))
    earlier = len(rows)
    for line, plan in plan_lessons.lessons():
        rows.append((parse(line), plan))
    if not all(model.accepts(text) for text, _ in rows):
        raise ValueError("Unsupported training input")
    return rows, earlier


def materials():
    synthetic, previous = generated()
    real, source = real_examples()
    candidates = defaultdict(list)
    for text, plan in synthetic:
        candidates[plan[0], len(text.values)].append((text, plan))
        candidates[plan[0], None].append((text, plan))
    rng = Random(391)
    authentic = real*3
    control, unmatched = [], 0
    for text, plan in authentic:
        pool = candidates[plan[0], len(text.values)]
        if not pool:
            unmatched += 1
            pool = candidates[plan[0], None]
        t, key = rng.choice(pool)
        control.append((t, (*key[:4], -1)))
    groups = dict(generated=synthetic+control, mixed=synthetic+authentic)
    # Fix the vocabulary across conditions. No authentic sentence enters the
    # generated arm, but its dictionary can reserve unused rows for real words.
    freq = Counter(w for text, _ in synthetic+real for w in text.words)
    vocab = {w: i for i, w in enumerate(sorted(w for w, n in freq.items() if n >= 2), 2)}
    if len(vocab)+2 > 8192 or NUM not in vocab:
        raise ValueError("Unsupported vocabulary")
    return groups, vocab, dict(earlier=previous, extra=len(synthetic)-previous,
                               real=len(real), draws=len(authentic), unmatched_arity=unmatched,
                               source=source, words=len(vocab), vocab=digest(vocab))


def data(rows, vocab):
    features, targets, readings = [], [], defaultdict(list)
    for text, key in rows:
        options = model.plans(len(text.values))
        target = model.labels(key, options)
        if not any(target):
            raise ValueError("Unbound training key")
        features.append(model.encode(text, vocab))
        targets.append(target+[False]*(model.LIMIT-len(target)))
        ids, links, _, _ = features[-1]
        readings[tuple(ids), tuple(links)].append(tuple(i for i, valid in enumerate(target) if valid))
    collisions = 0
    for choices in readings.values():
        counts = Counter(i for choice in choices for i in choice)
        collisions += len(choices)-max(counts.values())
    arrays = (*model.tensors(features), torch.tensor(targets))
    code = sha256()
    for arr in arrays:
        code.update(arr.numpy().tobytes())
    return arrays, dict(rows=len(rows), distinct=len(readings), forced=collisions,
                        inputs=code.hexdigest(), labels=Counter(p[0] for _, p in rows))


def fit(arrays, vocab, seed, device):
    torch.manual_seed(seed)
    net = model.Reader(vocab)
    initial = sha256(b"".join(p.detach().numpy().tobytes() for p in net.parameters())).hexdigest()
    net.to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=.003)
    for _ in range(EPOCHS):
        for ix in torch.randperm(len(arrays[0]), device=device).split(BATCH):
            ids, features, options, n, labels = (a[ix] for a in arrays)
            # Do not delete a literal or disturb exact identity or addresses.
            hide = (torch.rand(ids.shape, device=device) < .16) & ids.gt(1) & ids.ne(vocab[NUM])
            logits = net(ids.masked_fill(hide, 1), features, options, n)
            correct = logits.masked_fill(labels.logical_not(), -torch.inf)
            loss = (logits.logsumexp(1)-correct.logsumexp(1)).mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
    return net.cpu().eval().requires_grad_(False), initial


def train(folder):
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.backends.cudnn.allow_tf32 = False
    groups, vocab, source = materials()
    receipt = dict(training=source, device=device, vocab=digest(vocab),
                   torch=str(torch.__version__), epochs=EPOCHS, weights={}, data={})
    for arm in ARMS:
        cpu, audit = data(groups[arm], vocab)
        rows = [t.to(device) for t in cpu]
        receipt["data"][arm] = audit
        for seed in SEEDS:
            name = f"{arm}-{seed}"
            t = perf_counter()
            model, initial = fit(rows, vocab, seed, device)
            if arm != "generated" and initial != receipt["weights"][f"generated-{seed}"]["initial"]:
                raise ValueError("Changed starting state")
            path = folder/(name+".pt")
            with path.open("xb") as stream:
                torch.save(dict(format=FORMAT, arm=arm, seed=seed, vocab=vocab,
                                state=model.state_dict()), stream)
            raw = path.read_bytes()
            receipt["weights"][name] = dict(initial=initial, bytes=len(raw),
                parameters=sum(p.numel() for p in model.parameters()), sha256=sha256(raw).hexdigest(),
                seconds=round(perf_counter()-t, 5))
            print(name, file=sys.stderr, flush=True)
    return dict(**receipt, seconds=round(perf_counter()-start, 5))


def load(folder, record):
    roster = {f"{arm}-{seed}" for arm in ARMS for seed in SEEDS}
    if (folder.is_symlink() or set(record["weights"]) != roster
            or {p.name for p in folder.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Changed reader roster")
    result = {}
    for name in sorted(roster):
        f = folder/(name+".pt")
        if f.is_symlink() or not f.is_file() or f.stat().st_nlink != 1:
            raise ValueError("Invalid model file")
        b = f.read_bytes()
        spec = record["weights"][name]
        if len(b) != spec["bytes"] or sha256(b).hexdigest() != spec["sha256"]:
            raise ValueError("Different reader checkpoint")
        item = torch.load(BytesIO(b), weights_only=True, map_location="cpu")
        if (item["format"] != FORMAT or name != f'{item["arm"]}-{item["seed"]}'
                or digest(item["vocab"]) != record["vocab"]):
            raise ValueError("Invalid reader")
        net = model.Reader(item["vocab"])
        net.load_state_dict(item["state"])
        if sum(p.numel() for p in net.parameters()) != spec["parameters"]:
            raise ValueError("Changed architecture")
        result[name] = net.eval().requires_grad_(False)
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
