"""Train matched word readers with two anonymous order features on statement tokens.

Run as python experiments/train_addresses.py. Importing this module or loading
a checkpoint does not construct the training set or open held questions.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter

import torch
from torch import nn

from operation_reader import _label, vocabulary
from quantity_literals import NUM, SLOTS, WIDTH
import requested_program as base
from requested_program import BATCH, EPOCHS, SEEDS, prepare


FORMAT = "address-program-v1"
REPORT_FORMAT = "address-programs-v1"
ARMS = ("zero", "statement", "query")
F = base.F + 2
RESULTS = Path(__file__).resolve().parent / "results"
DIRECTORY = RESULTS / "address-programs"
REPORT = RESULTS / "address_programs.json"


def _ranks(tokens, shared):
    """Score the first occurrence of each shared type, from 1 down to 0."""
    ordered = dict.fromkeys(w for w in tokens if w in shared)
    scale = max(1, len(shared) - 1)
    return {w: 1 - k / scale for k, w in enumerate(ordered)}


def encode_one(sample, vocab, arm):
    if arm not in ARMS:
        raise ValueError("Unknown address arm")
    ids, features, pos, links = base.encode_one(sample, vocab, "words")
    text, start = sample
    statement, query = text.words[:start], text.words[start:]
    # Compare the original masked tokens so distinct unknown words stay distinct.
    # The vocabulary still supplies exactly the original lexical inputs.
    shared = (set(statement) & set(query)) - {NUM}
    source = {"zero": (), "statement": statement, "query": query}[arm]
    first = _ranks(source, shared)
    last = _ranks(reversed(source), shared)
    ranks = [(first.get(w, 0.), last.get(w, 0.)) for w in statement]
    ranks.extend([(0., 0.)] * (WIDTH - start))
    return ids, [f + r for f, r in zip(features, ranks, strict=True)], pos, links


def encode(samples, vocab, arm):
    return tuple(torch.tensor(x) for x in zip(*(encode_one(s, vocab, arm) for s in samples)))


class Reader(base.Reader):
    def __init__(self, vocab, arm, seed):
        if arm not in ARMS or seed not in SEEDS:
            raise ValueError("Unknown address arm or seed")
        super().__init__(vocab, arm, seed)
        # Add two trainable slices without consuming random draws. Keep every
        # prior channel, bias and downstream weight identical at initialization.
        self.local.weight = nn.Parameter(nn.functional.pad(
            self.local.weight.detach(), (0, 0, 0, F - base.F)))
        self.local.in_channels += F - base.F

    @torch.inference_mode()
    def scores(self, samples):
        """Raw masked logits [batch, operation, left slot, right slot]."""
        return self(*encode(samples, self.vocab, self.arm))

    @torch.inference_mode()
    def predict_many(self, samples):
        for start in range(0, len(samples), BATCH):
            scores = self.scores(samples[start:start+BATCH])
            for index in scores.flatten(1).argmax(1).tolist():
                op, pair = divmod(index, SLOTS * SLOTS)
                yield op, *divmod(pair, SLOTS)


def train(rows, arm, seed):
    samples = [prepare(raw) for raw, _ in rows]
    if any(t is None for t in samples):
        raise ValueError("Unsupported training row")
    vocab = vocabulary([t for t, _ in samples])
    inputs = encode(samples, vocab, arm)
    labels = torch.tensor([_label(t, p) for (t, _), (_, p) in zip(samples, rows, strict=True)])
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, arm, seed)
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for idx in torch.randperm(len(rows)).split(BATCH):
                scores = model(*(x[idx] for x in inputs)).flatten(1)
                loss = nn.functional.cross_entropy(scores, labels[idx])
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
        return model.eval()


def save(model, path):
    with Path(path).open("xb") as stream:
        torch.save(dict(format=FORMAT, arm=model.arm, seed=model.seed, vocab=model.vocab,
                        state=model.state_dict()), stream)


def load(path, arm, seed):
    """Load one independent checkpoint, without regenerating any data."""
    data = torch.load(path, weights_only=True, map_location="cpu")
    if (not isinstance(data, dict) or data.get("format") != FORMAT or data.get("arm") != arm
            or type(data.get("seed")) is not int or data["seed"] != seed):
        raise ValueError("Unexpected address checkpoint")
    vocab = data.get("vocab")
    if (not isinstance(vocab, dict) or vocab.get(NUM) != 2 or len(vocab) > 2305
            or any(not isinstance(w, str) or type(i) is not int for w, i in vocab.items())
            or sorted(vocab.values()) != list(range(2, len(vocab) + 2))):
        raise ValueError("Unexpected address vocabulary")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, arm, seed)
        model.load_state_dict(data["state"], strict=True)
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite parameter")
    return model.eval()


def variants():
    for arm in ARMS:
        for seed in SEEDS:
            yield f"{arm}-{seed}", arm, seed


def dataset():
    from train_requested import dataset as original_dataset
    return original_dataset()


def fit(directory=DIRECTORY, report=REPORT):
    directory, report = Path(directory), Path(report)
    if directory.exists() or report.exists():
        raise FileExistsError("Preserve earlier checkpoints and evidence")
    rows, _, _, inputs = dataset()
    directory.mkdir(parents=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    weights = {}
    for key, arm, seed in variants():
        start = perf_counter()
        model = train(rows, arm, seed)
        path = directory / f"{key}.pt"
        save(model, path)
        weights[key] = dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                            parameters=sum(p.numel() for p in model.parameters()),
                            seconds=round(perf_counter() - start, 3))
        print(key, weights[key]["seconds"], flush=True)
    with report.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(dict(format=REPORT_FORMAT, inputs=inputs, weights=weights,
                       batch=BATCH, epochs=EPOCHS), stream, sort_keys=True, indent=2)
        stream.write("\n")


def load_all(directory=DIRECTORY, report=REPORT):
    """Verify the manifest and checkpoint bytes independently of training sources."""
    ref = json.loads(Path(report).read_bytes())
    if (ref.get("format") != REPORT_FORMAT or ref.get("batch") != BATCH
            or ref.get("epochs") != EPOCHS
            or set(ref["weights"]) != {key for key, _, _ in variants()}):
        raise ValueError("Unexpected address manifest")
    models = {}
    for key, arm, seed in variants():
        info = ref["weights"][key]
        blob = (Path(directory) / f"{key}.pt").read_bytes()
        if len(blob) != info["bytes"] or sha256(blob).hexdigest() != info["sha256"]:
            raise ValueError("Changed address model")
        model = load(BytesIO(blob), arm, seed)
        if sum(p.numel() for p in model.parameters()) != info["parameters"]:
            raise ValueError("Changed parameter count")
        models[key] = model
    return models


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    torch.set_num_threads(1)
    fit(args.directory, args.report)
