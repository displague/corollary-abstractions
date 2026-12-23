"""Opt-in, CPU-only comparison of the nine frozen question-order fits.

Run python -B experiments/address_native.py --qualify after building the
trusted local release library. Every load repeats qualification in process.
Predict matching masks, absolute finite error <= 1e-4, and zero guarded
raw and count decision changes. No chat selection or approval file.
"""

import argparse
import ctypes as c
from hashlib import sha256
from itertools import chain
import json

import torch

try:
    import numpy as np
except ImportError:
    np = None

from operation_program import library_path
from question_contrasts import decode
import train_addresses as reader


TOLERANCE = 1e-4
MANIFEST = "d0bde6a741e3370bead0e00eacab76341769c46ba92c137594f4b4198d938c49"
# Sorted vocabulary JSON followed by the flat float32 model.parameters() bytes.
PINS = {
    "zero-11": "c2408f0246684d1059550f5cb7252213fcd7192dc3efea7f55ee1ff477443cb3",
    "zero-23": "4d07efbc8379c088cedb47ebdeedf8f48e96c2067bf37875a75bdb111f062a5a",
    "zero-47": "c25727d2f63af17e2a2e8d5f1a03506e13d1ba44c5074f814c2fa9fa82ddf8fc",
    "statement-11": "cebe08b6e2133d9db0efd7522db0d267bbcf38f084b298de36fefe49f0b97b87",
    "statement-23": "b128781ef5aa709c25a8be5a8d4586550269cd938351b413d677fb7a6f02a03d",
    "statement-47": "8a7ccbe0ade0736c7d535bd44e92b3482baa6df94e906609718b5942283771ff",
    "query-11": "f4f3c23f146b519c33dd76cff96da6625e6d7322f525ec112569f1d551c21f1e",
    "query-23": "3ba7c87599c101bb4f6f034fabb8897980f256a64f7e2699efd72d97e765a24a",
    "query-47": "4c211ede6102a4bccb7d626f450f4b49101c68b37d792c64a030a48d019896ca",
}
Weights = c.c_float * 18684
_ZERO = (0.,) * 10


class Turn(c.Structure):
    _fields_ = [("ids", c.c_uint32 * 128), ("features", c.c_float * 1280),
                ("pos", c.c_int32 * 10), ("links", c.c_uint32 * 20)]

    @classmethod
    def make(cls, encoded):
        ids, features, pos, links = encoded
        if (len(ids) != 128 or len(features) != 128 or any(len(r) != 10 for r in features)
                or len(pos) != 10 or len(links) != 10 or any(len(r) != 2 for r in links)):
            raise ValueError("Unexpected address input shape")
        links = tuple(chain.from_iterable(links))
        # ctypes silently truncates integers on assignment, even before the
        # kernel can check them against token positions and lexical addresses.
        for col, low, high in ((ids, 0, 230), (pos, -1, 127), (links, 0, 128)):
            if any(type(v) is not int or not low <= v <= high for v in col):
                raise ValueError("Invalid address integer")
        # ctypes zero-initializes the suffix. Validate it before skipping
        # hundreds of conversions for the padded rows of a short request.
        n = ids.index(0) if 0 in ids else 128
        if any(row != _ZERO for row in features[n:]):
            raise ValueError("Nonzero address padding")
        return cls(tuple(ids), tuple(chain.from_iterable(features[:n])), tuple(pos), links)


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("scores", c.c_float * 400)]


def parameters(model):
    key = f"{model.arm}-{model.seed}"
    if model.training or key not in PINS or model.embed.weight.shape != (231, 16):
        raise ValueError("Expected a frozen address fit")
    flat = torch.nn.utils.parameters_to_vector(model.parameters()).detach()
    if flat.dtype != torch.float32 or flat.numel() != Weights._length_:
        raise ValueError("Unexpected address parameter shape")
    weights = Weights(*flat.tolist())
    pin = sha256(json.dumps(model.vocab, sort_keys=True).encode() + bytes(weights)).hexdigest()
    if pin != PINS[key]:
        raise ValueError("Changed address vocabulary, parameter order or weights")
    return weights


def _mask(n):
    # Commutative operations are canonical. Literal positions increase
    # strictly, so their ordering is exactly the ordering of slot indices.
    return torch.tensor([i < n and j < n and (i < j if op in (0, 2) else i != j)
                         for op in range(4) for i in range(10) for j in range(10)])


_MASKS = {n: _mask(n) for n in range(2, 11)}
_ARRAY_MASKS = {n: np.array(m.tolist()) for n, m in _MASKS.items()} if np is not None else {}


def _checked(result, n):
    if result.status or n not in _MASKS:
        raise ValueError("Unsupported address input")
    # A cast-free copy. Nothing borrows a pointer to a temporary ctypes result.
    # Protect every ranking, including the first nonnegative result even
    # when the executor has to skip several programs. No literal values enter.
    if np is not None:
        data = np.frombuffer(result.scores, dtype=np.float32).copy()
        mask = _ARRAY_MASKS[n]
        values = data[mask]
        valid = np.isfinite(values).all() and np.isneginf(data[~mask]).all()
        close = valid and bool((np.diff(np.sort(values)) <= 2*TOLERANCE).any())
        row = torch.frombuffer(data, dtype=torch.float32)
    else:
        row = torch.frombuffer(result.scores, dtype=torch.float32).clone()
        mask = _MASKS[n]
        values = row[mask]
        valid = values.isfinite().all() and row[~mask].isneginf().all()
        close = valid and bool((values.sort().values.diff() <= 2*TOLERANCE).any())
    if not valid:
        raise ValueError("Changed mask or invalid address logit")
    return row.reshape(4, 10, 10), close


class _Native:
    def __init__(self, reference, weights, call):
        self.reference, self.weights, self.call = reference, weights, call
        self.vocab = dict(reference.vocab)
        self.arm, self.seed = reference.arm, reference.seed
        self.calls = self.fallbacks = 0

    def _direct(self, sample):
        turn = Turn.make(reader.encode_one(sample, self.vocab, self.arm))
        result = self.call(c.byref(self.weights), c.byref(turn))
        return _checked(result, len(sample[0].values))

    def _score(self, sample):
        self.calls += 1
        try:
            scores, close = self._direct(sample)
            if not close:
                return scores
        except (ValueError, OSError, c.ArgumentError, OverflowError):
            pass
        self.fallbacks += 1
        return self.reference.scores([sample])[0]

    @torch.inference_mode()
    def scores(self, samples):
        return torch.stack([self._score(s) for s in samples])

    @torch.inference_mode()
    def predict(self, sample):
        index = self._score(sample).argmax().item()
        op, pair = divmod(index, 100)
        return op, *divmod(pair, 10)


@torch.inference_mode()
def compare(model, samples):
    """Check the direct kernel before allowing any rounding fallback."""
    samples = list(samples)
    if not samples:
        raise ValueError("Empty address comparison")
    direct, reference, guarded = [], [], []
    near = 0
    for sample in samples:
        scores, close = model._direct(sample)
        expected = model.reference.scores([sample])[0]
        direct.append(scores)
        reference.append(expected)
        guarded.append(expected if close else scores)
        near += close
    a, b = torch.stack(direct), torch.stack(reference)
    finite = a.isfinite()
    if not torch.equal(finite, b.isfinite()) or not b[~finite].isneginf().all():
        raise ValueError("Different address masks")
    error = (a[finite] - b[finite]).abs().max().item()
    if error > TOLERANCE:
        raise ValueError(f"Address error {error} exceeds tolerance")
    trusted = decode(samples, b)

    def changes(rows):
        return [sum(a != b for a, b in zip(native, prior, strict=True))
                for native, prior in zip(decode(samples, rows), trusted, strict=True)]

    raw, count = changes(a)
    guarded_raw, guarded_count = changes(torch.stack(guarded))
    if guarded_raw or guarded_count:
        raise ValueError("Changed guarded address decision")
    return dict(inputs=len(samples), finite=int(finite.sum()), masked=int((~finite).sum()),
                max_error=error, near_ties=near, raw_mismatches=raw, count_mismatches=count,
                guarded_raw_mismatches=guarded_raw, guarded_count_mismatches=guarded_count)


def probes():
    """Synthetic only, covering every slot count and both extremes of padding."""
    lines = [
        "2 3",
        "Kivo owns 31 tokens. Zalo owns 9 tokens. Compare Kivo to Zalo.",
        "Kivo owns 31 tokens. Zalo owns 9 tokens. Compare Zalo to Kivo.",
        "4 " + "reeds " * 124 + "0. How many?",
    ]
    for n in range(2, 11):
        lines.append(" ".join(f"{i} pebbles" for i in range(n)) + ". How many pebbles?")
    return [reader.prepare(line) for line in lines]


def load_all(directory=reader.DIRECTORY, report=reader.REPORT):
    """Use only with a trusted local release build. No persistent activation."""
    def check_manifest():
        if sha256(report.read_text(encoding="utf8").encode()).hexdigest() != MANIFEST:
            raise ValueError("Changed address manifest")

    check_manifest()
    models = reader.load_all(directory, report)
    if set(models) != PINS.keys() or any(k != f"{m.arm}-{m.seed}" for k, m in models.items()):
        raise ValueError("Changed address roster")
    weights = {k: parameters(m) for k, m in models.items()}
    check_manifest()
    call = c.CDLL(str(library_path().resolve(strict=True))).corollary_address_v1
    call.argtypes = [c.POINTER(Weights), c.POINTER(Turn)]
    call.restype = Scores
    tests = probes()
    native = {k: _Native(m, weights[k], call) for k, m in models.items()}
    for model in native.values():
        model.qualification = compare(model, tests)
    return native


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualify", action="store_true", required=True)
    parser.parse_args()
    torch.set_num_threads(1)
    print(json.dumps({k: m.qualification for k, m in load_all().items()}, sort_keys=True, indent=2))
