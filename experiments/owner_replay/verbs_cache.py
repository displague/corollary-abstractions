"""Build external token scores without any evaluation text. See VERBS.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from time import perf_counter

import torch
from torch.nn.functional import normalize

from experiments import participant_lexicon, role_vectors
from experiments.owner_choice import plain
from .observer_loss import CONTRASTS


BATCH = 128


def grams(word):
    text = "^"+word+"$"
    counts = Counter(text[i:i+3] for i in range(len(word)))
    length = sqrt(sum(v*v for v in counts.values()))
    return {k: v/length for k, v in counts.items()}


def character_direction(pairs):
    vector = Counter()
    for yes, no in pairs:
        vector.update(grams(yes))
        vector.subtract(grams(no))
    length = sqrt(sum(v*v for v in vector.values()))
    return {k: v/length for k, v in vector.items()}


def project(rows):
    left, right = rows[::2], rows[1::2]
    return normalize((left-right).sum(dim=0), dim=0)


def build(directory):
    from experiments import dictionary_search
    start = perf_counter()
    table = participant_lexicon.load()
    words = sorted(table)
    examples = [w for pair in CONTRASTS for w in pair]
    if not set(examples) <= set(words):
        raise ValueError("Missing training verbs")
    identity = {w: (-1 if i % 2 else 1) for i, w in enumerate(examples)}
    char = character_direction(CONTRASTS)
    domains = normalize(torch.tensor([table[w] for w in words], dtype=torch.float64), dim=1)
    index = {w: i for i, w in enumerate(words)}
    domain_scores = domains @ project(domains[[index[w] for w in examples]])
    split = perf_counter()
    encoder = role_vectors.Encoder()

    def vectors(batch):
        return torch.stack([r[0] for r in encoder([([w], ()) for w in batch])]).double()

    direction = project(vectors(examples))
    setup = perf_counter()
    scores = []
    for i in range(0, len(words), BATCH):
        scores.extend((vectors(words[i:i+BATCH]) @ direction).tolist())
    end = perf_counter()
    rows = []
    for w, s, d in zip(words, scores, domain_scores.tolist(), strict=True):
        c = sum(v*char.get(k, 0.) for k, v in grams(w).items())
        rows.append((w, round(s, 6), round(c, 6), round(d, 6), identity.get(w, 0)))
    # Compact sorted text table. Keep the licensed dictionary data outside Git.
    raw = json.dumps(rows, separators=(",", ":"), allow_nan=False).encode()
    directory.mkdir(parents=True, exist_ok=False)
    with (directory/"scores.dat").open("xb") as f:
        f.write(raw)
    return dict(words=len(words), batch=BATCH, training=CONTRASTS,
                source=participant_lexicon.SHA256, encoder=encoder.info, files=dictionary_search.FILES,
                bytes=len(raw), sha256=sha256(raw).hexdigest(), torch=str(torch.__version__),
                lexicon_seconds=round(split-start, 4), encoder_seconds=round(setup-split, 4),
                batches_seconds=round(end-setup, 4), total_seconds=round(perf_counter()-start, 4))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(build(args.directory), indent=2, sort_keys=True))
