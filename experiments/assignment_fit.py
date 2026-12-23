"""ADR 0162. A small independent owner scorer, no arithmetic or label access at inference."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import perf_counter

import torch

import assignment_reader as net
import portion_fit as common

HERE = Path(__file__).resolve().parent
FORMAT = "candidate-assignment-v1"
EPOCHS = 72
PATTERN = re.compile(r"{([abmnx])}")


def skeleton(text):
    order = PATTERN.findall(text)
    if (sorted(order) != list("abmnxx") or order.index("a") > order.index("b")
            or order.index("m") > order.index("n")
            or any(marker not in text for marker in ("{m} {x}", "{n} {x}"))):
        raise ValueError("Invalid participant or literal")
    return order


def examples():
    positive = json.loads((HERE/"assignment_lessons.json").read_bytes())
    negative = json.loads((HERE/"assignment_uncertain.json").read_bytes())
    if len(positive) != 40 or len(negative) != 32:
        raise ValueError("Changed teaching roster")
    for left, right in positive:
        if skeleton(left) != skeleton(right):
            raise ValueError("Participant or literal order changed")
        yield left, (0, 1)
        yield right, (1, 0)
    for template in negative:
        skeleton(template)
        yield template, (2, 2)


def material():
    rows = list(examples())
    inputs = []
    for raw, labels in rows:
        text = raw.format(a="Qivor", b="Drelvi", m=17, n=43, x="beads")
        line = net.dr.scan(text, ("beads", "spools"))
        if not line or line.names != ("qivor", "drelvi") or [n.value for n in line.numbers] != [17, 43]:
            raise ValueError(f"Misaligned lesson: {raw}")
        inputs.append(net.features(line))
    words = {w for case in inputs for row in case for w in row}
    vocab = {w: i for i, w in enumerate(sorted(words), 2)}
    data = [net.encode(case, vocab) for case in inputs]
    if len(set(map(common.digest, data))) != len(rows):
        raise ValueError("Training collision or duplicate")
    order = quality([(0, 1)]*len(rows), [label for _, label in rows])
    receipt = dict(positive_pairs=40, unknown=32, collisions=0, order=order,
                   lessons=common.digest(rows), encoded=common.digest(data),
                   common=common.digest(sorted(net.dr.common())))
    return vocab, torch.tensor(data), torch.tensor([label for _, label in rows]), receipt


def quality(pred, gold):
    hits = [tuple(row) == tuple(label) for row, label in zip(pred, gold, strict=True)]
    return dict(exact=sum(hits[:80]), pairs=sum(a and b for a, b in zip(hits[:80:2], hits[1:80:2])),
                withheld=sum(hits[80:]))


def train(folder):
    start = perf_counter()
    vocab, x, gold, spec = material()
    print("Checked all teaching pairs, no collisions.", file=sys.stderr, flush=True)
    folder.mkdir(parents=True, exist_ok=False)
    weights = {}
    fits = []
    for seed in common.SEEDS:
        begin = perf_counter()
        torch.manual_seed(seed)
        scorer = net.Scorer(vocab)
        opt = torch.optim.AdamW(scorer.parameters(), lr=0.008)
        for _ in range(EPOCHS):
            for indices in torch.randperm(len(x)).split(32):
                batch = x[indices]
                # The same dropped word in all views. Never drop a semantic marker.
                mask = torch.rand((len(batch), 1, net.dr.WIDTH)) < 0.12
                for tag in ("<bound>", "<who>", "<peer>", "<value>", "<other>"):
                    mask &= batch.ne(vocab[tag]).all(1, keepdim=True)
                scores = scorer(batch.masked_fill(mask & batch.ne(0), 1))
                loss = torch.nn.functional.cross_entropy(scores.reshape(-1, 3), gold[indices].reshape(-1))
                if not torch.isfinite(loss):
                    raise ValueError("Non-finite loss")
                opt.zero_grad()
                loss.backward()
                opt.step()
        with torch.inference_mode():
            predictions = scorer.eval()(x).argmax(-1)
        fits.append(predictions)
        name = f"assignment-{seed}"
        path = folder/(name+".pt")
        with path.open("xb") as stream:
            torch.save(dict(format=FORMAT, arm="assignment", seed=seed, vocab=vocab,
                            state=scorer.state_dict()), stream)
        raw = path.read_bytes()
        weights[name] = dict(parameters=sum(p.numel() for p in scorer.parameters()), bytes=len(raw),
                             sha256=sha256(raw).hexdigest(), seconds=round(perf_counter()-begin, 5),
                             fit=quality(predictions.tolist(), gold.tolist()))
        print(name, file=sys.stderr, flush=True)
    # A majority applies to the entire mapping, not separate literal decisions.
    panel = [next((r for r in group if group.count(r) >= 2), ()) for group in
             zip(*(x.tolist() for x in fits), strict=True)]
    return dict(vocab=common.digest(vocab), words=len(vocab), epochs=EPOCHS, training=spec,
                torch=str(torch.__version__), weights=weights, fitted=quality(panel, gold.tolist()),
                seconds=round(perf_counter()-start, 5))


def load(folder, record):
    if record["training"]["common"] != common.digest(sorted(net.dr.common())):
        raise ValueError("Different common words")
    group = common.load(folder, record, arms=("assignment",), reader=net.Scorer, version=FORMAT)
    return tuple(group[f"assignment-{s}"] for s in common.SEEDS)


if __name__ == "__main__":
    from unittest.mock import patch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
