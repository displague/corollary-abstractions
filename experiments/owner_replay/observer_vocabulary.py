"""Can external verb features distinguish and transfer a polarity contrast?"""
from collections import Counter
from itertools import product
import json
from statistics import median
from time import perf_counter_ns

import torch
from torch.nn.functional import normalize

from experiments import participant_lexicon as lexicon, role_vectors
from experiments.owner_choice import learn, plain
from .observer_loss import CONTRASTS


def transfer(matrix):
    if (matrix.ndim != 2 or not matrix.isfinite().all() or len(matrix) % 2
            or not 4 <= len(matrix) <= 16):
        raise ValueError("Expected two through eight pairs")
    x = normalize(matrix.double(), dim=1).reshape(len(matrix)//2, 2, -1)
    n = len(x)
    signs = torch.tensor(list(product((1., -1.), repeat=n)), dtype=x.dtype)
    # For each orientation, give the held-out pair exactly zero weight.
    mask = 1. - torch.eye(n, dtype=x.dtype)
    directions = (signs[:, None, :] * mask) @ (x[:, 0] - x[:, 1])
    # Numerical noise around a tie should never buy a decision.
    eps = 1.e-10
    directions[directions.norm(dim=2) <= eps] = 0
    scores = torch.einsum("fid,ijd->fij", normalize(directions, dim=2), x)
    signed = scores*signs[:, :, None]*torch.tensor([1., -1.])
    complete = (signed > eps).all(2).sum(1)
    result = int(complete[0])
    return dict(pairs=n, distinguishable=int(((x[:, 0]-x[:, 1]).norm(dim=1) > eps).sum()),
                complete=result, right=int((signed[0] > eps).sum()),
                wrong=int((signed[0] < -eps).sum()), ties=int((signed[0].abs() <= eps).sum()),
                ordered=int((signed[0].sum(1) > eps).sum()), flips=len(signs),
                at_least=int((complete >= result).sum()), scores=scores[0].tolist())


def features(lines, mode, table, encoder):
    if mode == "minilm":
        return torch.stack([v[0] for v in encoder([(line, ()) for line in lines])])
    if mode == "domains":
        empty = (0,)*lexicon.WIDTH
        return torch.tensor([[sum(c) for c in zip(*(table.get(t, empty) for t in line), strict=True)]
                             for line in lines])
    if mode == "identity":
        rows = [Counter(line) for line in lines]
    elif mode == "trigrams":
        rows = [Counter(t[i:i+3] for token in line for t in ["^"+token+"$"]
                        for i in range(len(t)-2)) for line in lines]
    else:
        raise ValueError("Unknown vocabulary")
    words = sorted(set().union(*rows))
    return torch.tensor([[row[t] for t in words] for row in rows])


def run():
    start = perf_counter_ns()
    table = lexicon.load()
    split = perf_counter_ns()
    encoder = role_vectors.Encoder()
    done = perf_counter_ns()
    results = {}
    words = [w for pair in CONTRASTS for w in pair]
    for subject in ("bare", "I", "Pavel"):
        lines = [[word] if subject == "bare" else learn.tokenize(
            f"{subject} {word} that Tara's lufel holds 25 pins.".casefold()) for word in words]
        results[subject] = {}
        for mode in ("identity", "trigrams", "domains", "minilm"):
            matrix = features(lines, mode, table, encoder)
            stats = transfer(matrix)
            times = []
            for _ in range(5):
                start_query = perf_counter_ns()
                repeated = features(lines, mode, table, encoder)
                times.append((perf_counter_ns()-start_query)/1e6)
                if not torch.equal(matrix, repeated):
                    raise ValueError("Unstable repeated input")
            results[subject][mode] = dict(**stats, batch_ms=round(median(times), 5))
    return dict(results=results, pairs=CONTRASTS, encoder=encoder.info, wordnet=lexicon.SHA256,
                wordnet_hits=sum(w in table for w in words), wordnet_ms=round((split-start)/1e6, 4),
                encoder_ms=round((done-split)/1e6, 4), torch=str(torch.__version__))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
