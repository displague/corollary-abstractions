"""Optional CPU accelerator for the three frozen external participant readers."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import tempfile

import torch

import expression_engine
from owned import Participants
import participant_reader as reader

ROOT = Path(__file__).resolve().parent
BINARY = expression_engine.BINARY
# Sorted vocabulary JSON followed by original float32 parameters in seed order.
PIN = "b7b84f0f530368c383c6c8da3f2e2fa0a5c326a9b61bcc9eb47871ab5a19bafd"
TOLERANCE = 1e-4
Weights = c.c_float * (3 * 18383)
Turn = c.c_uint8 * (40 * 17)


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("logits", (c.c_float * 241) * 3)]


def stamp():
    return Path.home()/".cache"/"corollary"/"participants"/(expression_engine._key()+".json")


def receipt():
    sources = ("participant_native.py", "participant_parity.py", "participant_reader.py",
               "participant_lexicon.py", "concepts.py", "owned.py", "relation_types.py",
               "external_rates.py", "expression_engine.py",
               "rust_executor/src/lib.rs", "rust_executor/src/participant.rs")
    hashes = {f: sha256((ROOT/f).read_text(encoding="utf8").encode()).hexdigest() for f in sources}
    return json.dumps(dict(version=1, binary=sha256(BINARY.read_bytes()).hexdigest(),
                           checkout=expression_engine._key(), pin=PIN, sources=hashes,
                           wordnet=reader.lexicon.SHA256), sort_keys=True).encode()


def parameters(models):
    if len(models) != 3 or any(type(m) is not reader.Reader or m.training or
                               m.vocab != models[0].vocab or m.domains is not models[0].domains
                               for m in models):
        raise ValueError("Expected three frozen external readers with shared inputs")
    digest = sha256(json.dumps(models[0].vocab, sort_keys=True).encode())
    packed = bytearray()
    gru = ((96, 40), (96, 32), (96,), (96,))
    shapes = ((155, 24), *gru, *gru, (1, 64), (1,), (6, 64), (6,))
    for m in models:
        for (name, p), shape in zip(m.named_parameters(), shapes, strict=True):
            if p.shape != shape or p.dtype != torch.float32 or p.device.type != "cpu":
                raise ValueError("Expected original float32 CPU model")
            a = p.detach().numpy()
            digest.update(a.tobytes())
            # Pack GRU weights once so Rust can vectorize across all gates.
            packed.extend((a.T if name.startswith("context.weight_") else a).tobytes())
    if len(packed) != c.sizeof(Weights) or digest.hexdigest() != PIN:
        raise ValueError("Changed participant vocabulary, weights or order")
    if models[0].domains != reader.lexicon.load():
        raise ValueError("Changed verb features")
    return Weights.from_buffer_copy(packed)


def decision(row, *, guard=False):
    gate = row[0]
    if guard and abs(gate) <= TOLERANCE:
        raise ValueError("Uncertain gate")
    if gate <= 0:
        return None
    indices = []
    for i in range(6):
        col = row[i+1::6]
        best = max(range(len(col)), key=col.__getitem__)
        if guard and col[best] - max(col[:best]+col[best+1:], default=-math.inf) <= 2*TOLERANCE:
            raise ValueError("Uncertain pointer")
        indices.append(best)
    return Participants(*indices)


class Native:
    def __init__(self, models):
        self.models = tuple(models)
        self.weights = parameters(self.models)
        self.call = c.CDLL(str(BINARY.resolve(strict=True))).corollary_participants_v1
        self.call.argtypes = [c.POINTER(Weights), c.POINTER(Turn)]
        self.call.restype = Scores
        self.fallbacks = self.calls = 0

    def logits(self, turn):
        first = self.models[0]
        rows = reader.encode(turn, first.vocab, first.domains)
        if len(rows) != 40 or any(len(row) != 17 for row in rows):
            raise ValueError("Unexpected participant feature shape")
        data = b"".join(map(bytes, rows))
        result = self.call(c.byref(self.weights), c.byref(Turn.from_buffer_copy(data)))
        if result.status:
            raise ValueError("Unsupported participant input")
        rows = [list(row) for row in result.logits]
        end = 1 + 6 * len(turn.tokens)
        for row in rows:
            if (not all(map(math.isfinite, row)) or min(row[:end]) <= -1e4
                    or any(v != -1e4 for v in row[end:])):
                raise ValueError("Bad participant scores or mask")
        return rows

    def votes(self, turn):
        self.calls += 1
        try:
            return [decision(row, guard=True) for row in self.logits(turn)]
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            self.fallbacks += 1
            return [m.classify(turn) for m in self.models]


def select(models):
    try:
        with stamp().open("rb") as approval:
            saved = approval.read(4096)
        if saved == receipt():
            return Native(models)
    except (AttributeError, ImportError, OSError, RuntimeError, TypeError, ValueError):
        pass
    return None


def qualify():
    from participant_parity import compare, load, synthetic

    start = receipt()
    with torch.inference_mode():
        result = compare(Native(load()), synthetic())
    if receipt() != start:
        raise ValueError("Files changed during qualification")
    path = stamp()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(start)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--qualify", action="store_true")
    mode.add_argument("--disable", action="store_true")
    torch.set_num_threads(1)
    if parser.parse_args().qualify:
        print(json.dumps(qualify(), sort_keys=True))
    else:
        stamp().unlink(missing_ok=True)
        print("Disabled native participants for new sessions.")
