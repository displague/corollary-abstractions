"""Optional frozen three-voter GRU. Only a local parity run can enable this build."""
import argparse
import ctypes as c
from hashlib import sha256
from itertools import chain
import json
import math
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import torch

import expression_engine
import quantity_reader as reader

ROOT = Path(__file__).resolve().parent
BINARY = expression_engine.BINARY
# Sorted vocabulary JSON, then the three loaded float32 parameter vectors in seed order.
PIN = "aed229a683dfa3102eb7d8dcc25bea678383e3f2cf6fd330ac5212ebd5fa623b"
TOLERANCE = 1e-4
LENGTHS = (3, 10, 11, 10, 10, 10)
Weights = c.c_float * (3 * 47913)


class Turn(c.Structure):
    _fields_ = [("ids", c.c_uint32*128), ("extra", c.c_float*640), ("pos", c.c_int32*10),
                ("new", c.c_float*70), ("old", c.c_float*70), ("mask", c.c_uint32*10),
                ("summary", c.c_float*8)]

    @classmethod
    def make(cls, features):
        ids, extra, pos, new, old, mask, summary = features
        cols = (ids, chain.from_iterable(extra), pos, chain.from_iterable(new),
                chain.from_iterable(old), mask, summary)
        arrays = []
        for (_, kind), col in zip(cls._fields_, cols, strict=True):
            items = tuple(col)
            if len(items) != kind._length_:
                raise ValueError("Unexpected quantity shape")
            if kind._type_ != c.c_float and any(type(v) not in (int, bool) or not -1 <= v < 2329 for v in items):
                raise ValueError("Invalid integer input")
            arrays.append(kind(*items))
        return cls(*arrays)


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("scores", (c.c_float*54)*3)]


def stamp():
    return Path.home()/".cache"/"corollary"/"quantity"/(expression_engine._key()+".json")


def receipt():
    sources = ("quantity_native.py", "quantity_reader.py", "quantity_literals.py", "quantity_chat.py",
               "quantity_parity.py", "rust_executor/src/lib.rs", "rust_executor/src/quantity.rs")
    hashes = {f: sha256((ROOT/f).read_text(encoding="utf8").encode()).hexdigest() for f in sources}
    return json.dumps(dict(version=1, binary=sha256(BINARY.read_bytes()).hexdigest(), pin=PIN,
                           sources=hashes, checkout=expression_engine._key()), sort_keys=True).encode()


def parameters(models):
    if len(models) != 3 or any(model.training or model.vocab != models[0].vocab for model in models):
        raise ValueError("Frozen ensemble required")
    digest = sha256(json.dumps(models[0].vocab, sort_keys=True).encode())
    data = torch.nn.utils.parameters_to_vector(p for model in models for p in model.parameters())
    raw = data.detach().numpy().tobytes()
    digest.update(raw)
    if len(raw) != c.sizeof(Weights) or digest.hexdigest() != PIN:
        raise ValueError("Changed quantity vocabulary, architecture, weights or order")
    return Weights.from_buffer_copy(raw)


def close_call(row, text=None, prior=True):
    """Any pair that could change an action or a pointer from rounding needs a reference."""
    def close(values, rank=1):
        best = sorted(values, reverse=True)
        return best[rank-1] - best[rank] <= 2*TOLERANCE

    if close(row[:3]):
        return True
    kind = max(range(3), key=row.__getitem__)
    if kind == 0:
        if text is not None and len(text.values) < 2:
            return False
        factors = sorted(range(10), key=lambda i: row[3+i], reverse=True)
        a, b = factors[:2]
        return (close(row[3:13], 2) or close(row[13:24])
                or abs(row[24+a]-row[24+b]) <= 2*TOLERANCE)
    return kind == 1 and bool(prior) and (close(row[34:44]) or close(row[44:54]))


class Native:
    def __init__(self, models):
        self.models = tuple(models)
        self.weights = parameters(models)
        self.vocab = dict(models[0].vocab)
        self.call = c.CDLL(str(BINARY.resolve(strict=True))).corollary_quantity_v1
        self.call.argtypes = [c.POINTER(Weights), c.POINTER(Turn)]
        self.call.restype = Scores
        self.fallbacks = self.calls = 0

    def logits(self, text, prior):
        turn = Turn.make(reader.features(text, prior, self.vocab))
        result = self.call(c.byref(self.weights), c.byref(turn))
        if result.status:
            raise ValueError("Unsupported quantity input")
        rows = [list(row) for row in result.scores]
        if not all(map(math.isfinite, chain.from_iterable(rows))):
            raise ValueError("Non-finite scores")
        n = len(text.values)
        m = len(prior.values) if prior else 0
        for row in rows:
            for offset in (3, 14, 24, 34, 44):
                active = m if offset == 34 else n
                if any(x <= -1e4 if i < active else x != -1e4 for i, x in enumerate(row[offset:offset+10])):
                    raise ValueError("Unexpected pointer mask")
        return rows

    def votes(self, text, prior):
        self.calls += 1
        try:
            rows = self.logits(text, prior)
            if not any(close_call(row, text, prior) for row in rows):
                return decisions(rows, text, prior)
        except (ValueError, OSError, c.ArgumentError, OverflowError):
            pass
        self.fallbacks += 1
        return [model.read(text, prior) for model in self.models]

    def consensus(self, text, prior):
        return reader.agree(self.votes(text, prior))


def decisions(rows, text, prior):
    return [reader.Reader.decide(row.split(LENGTHS), text, prior)
            for row in torch.tensor(rows, dtype=torch.float32)]


def select(models):
    try:
        with stamp().open("rb") as approval:
            saved = approval.read(4096)
        if saved == receipt():
            return Native(models)
    except (AttributeError, ImportError, OSError, RuntimeError, ValueError, TypeError):
        pass
    return None


def qualify():
    from quantity_parity import load, compare
    start = receipt()
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        counts = compare(Native(load()), synthetic=True)
    if receipt() != start:
        raise ValueError("Changed files during qualification")
    path = stamp()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(start)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--qualify", action="store_true")
    group.add_argument("--disable", action="store_true")
    torch.set_num_threads(1)
    if parser.parse_args().qualify:
        print(json.dumps(qualify(), sort_keys=True))
    else:
        stamp().unlink(missing_ok=True)
        print("Disabled native quantity inference for new sessions.")
