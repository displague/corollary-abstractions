"""Fit matched conversational readers, with or without spoken English tagging."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import time
import zipfile

import torch
from torch.nn.functional import cross_entropy

from concept_examples import examples
from concept_reader import DIRECTORY, English, SEEDS, encode
from concepts import ACTS, LIMIT, tokenize

ROOT = Path(__file__).resolve().parents[1]


def speech(path):
    """Split by document before learning counts, tags, or vocabulary."""
    sources = json.loads((ROOT / "data_sources/manifest.json").read_bytes())["sources"]
    pin = next(x for x in sources if x["id"] == "corpusdata-coca-wlp")
    if hashlib.sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("Expected the pinned COCA word/lemma/tag sample")
    documents = defaultdict(list)
    with zipfile.ZipFile(path) as archive, archive.open("wlp_spok.txt") as f:
        for line in f:
            fields = line.rstrip(b"\r\n").split(b"\t")
            if len(fields) != 4:
                continue
            doc, word, lemma, tag = fields
            if not tag or not lemma.strip() or word.startswith(b"@"):
                continue
            # Coarsen annotation to the first two characters of the primary tag.
            label = tag.split(b"_")[0][:2]
            for t in tokenize(word.decode("cp1252", errors="replace")):
                documents[doc].append((t, label))
    split = ([], [])
    for i, key in enumerate(sorted(documents)):
        split[int(i % 10 == 0)].append(documents[key])
    return split


def vocabularies(docs, rows):
    frequencies = Counter(w for d in docs for w, _ in d if w.isalpha())
    base = {w for w, _ in frequencies.most_common(5000)}
    base.update({w for tokens, *_ in rows for w in tokens} - {"ziv", "zivs", "pebs", "7"})
    tags = sorted({tag for doc in docs for _, tag in doc})
    return {word: i for i, word in enumerate(sorted(base), 4)}, dict(zip(tags, range(len(tags))))


def tensors(rows, device):
    return [torch.tensor(x, device=device) for x in zip(*rows, strict=True)]


def parts(docs, vocab, tags, device):
    def chunks():
        for doc in docs:
            for i in range(0, len(doc), LIMIT):
                tokens, labels = zip(*doc[i:i+LIMIT])
                # -1 ignores padding. A held-out tag unseen in training is a miss.
                y = [-1] + [tags.get(t, len(tags)) for t in labels] + [-1]*(LIMIT-len(tokens))
                yield *encode(tokens, vocab), y
    return tensors(chunks(), device)


def semantic(rows, vocab, device):
    rng = random.Random(128)
    plural = [t for t in vocab if t.isalpha() and t.endswith("s")]
    nouns = [t for t in vocab if t.isalpha() and not t.endswith("s")]

    def materialize():
        for tokens, act, name, unit in rows:
            assert len(tokens) <= LIMIT
            pos = tokens.index("7") if act in ("define", "count", "fill") else -1
            # Anonymous tokens may be unknown or ordinary unrelated words.
            surface = list(tokens)
            for i, token in enumerate(tokens):
                if token in ("ziv", "zivs", "pebs") and rng.random() < .55:
                    surface[i] = rng.choice(nouns if token == "ziv" else plural)
            yield (*encode(surface, vocab), ACTS.index(act), [name+1, unit+1, pos+1])
    return tensors(materialize(), device)


def lookup(train, test, size, tags):
    counts = torch.zeros(size, tags, dtype=torch.long, device=train[0].device)
    ids, _, gold = train
    keep = gold.ge(0)
    counts.index_put_((ids[keep], gold[keep]), torch.ones_like(gold[keep]), accumulate=True)
    ids, _, gold = test
    return int((counts.argmax(1)[ids] == gold).sum())


@torch.inference_mode()
def accuracy(net, test):
    ids, suffix, gold = test
    correct = 0
    for x, end, y in zip(ids.split(256), suffix.split(256), gold.split(256), strict=True):
        logits = net.tags(net.contextualize(x, end))
        correct += int((logits.argmax(-1) == y).sum())
    return correct


def fit(net, data, epochs, *, grammar, seed, replay=None):
    ids, suffix, labels, *pointers = data
    torch.manual_seed(seed)
    sampling = torch.Generator(device=ids.device).manual_seed(seed + 1000)
    optimizer = torch.optim.AdamW(net.parameters(), lr=.004)
    for _ in range(epochs):
        for ix in torch.randperm(len(ids), device=ids.device).split(192):
            x = ids[ix]
            hide = torch.rand_like(x, dtype=torch.float) < (.04 if grammar else .10)
            x = x.masked_fill(hide & (x >= 4), 1)
            if grammar:
                logits = net.tags(net.contextualize(x, suffix[ix]))
                loss = cross_entropy(logits.transpose(1, 2), labels[ix], ignore_index=-1)
            else:
                logits, address = net(x, suffix[ix])
                loss = cross_entropy(logits, labels[ix]) + cross_entropy(address, pointers[0][ix])
                if replay is not None:
                    words, ends, target = replay
                    j = torch.randint(len(words), (len(ix),), generator=sampling, device=x.device)
                    tags = net.tags(net.contextualize(words[j], ends[j]))
                    loss = loss + cross_entropy(tags.transpose(1, 2), target[j], ignore_index=-1)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT/"data_sources/archives/coca-samples-wlp.zip")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    parser.add_argument("--arms", nargs="+", choices=("english", "scratch", "replay"),
                        default=("english", "scratch", "replay"))
    args = parser.parse_args()
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    args.output.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    train, test = speech(args.archive)
    rows = examples()
    vocab, tags = vocabularies(train, rows)
    data = parts(train, vocab, tags, args.device)
    unseen = parts(test, vocab, tags, args.device)
    task = semantic(rows, vocab, args.device)
    meta = dict(train_documents=len(train), test_documents=len(test),
                train_tokens=int(data[2].ge(0).sum()), test_tokens=int(unseen[2].ge(0).sum()),
                lookup=lookup(data, unseen, len(vocab)+4, len(tags)),
                vocabulary=len(vocab), examples=len(rows))
    print(meta, flush=True)
    for seed in SEEDS:
        for arm in args.arms:
            path = args.output / f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            torch.manual_seed(seed)
            net = English(vocab, len(tags)).to(args.device)
            metrics = dict(meta, parameters=sum(p.numel() for p in net.parameters()))
            if arm != "scratch":
                fit(net, data, 3, grammar=True, seed=seed)
                metrics["tagged"] = accuracy(net, unseen)
            fit(net, task, 9, grammar=False, seed=seed, replay=data if arm == "replay" else None)
            metrics["retained"] = accuracy(net, unseen) if arm != "scratch" else None
            with path.open("xb") as f:
                torch.save(dict(schema=1, seed=seed, acts=ACTS, tags=len(tags), arm=arm,
                                vocab=vocab, metrics=metrics, state=net.cpu().state_dict()), f)
            print(path.name, metrics, round(time.perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
