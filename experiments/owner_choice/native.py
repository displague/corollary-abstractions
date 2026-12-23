"""Opt-in CPU forward pass for the six frozen choice readers.

Run python -m experiments.owner_choice.native --qualify only with a trusted
local release build. No code here promotes a proposal to an accepted fact.
"""
import argparse
import ctypes as c
from hashlib import sha256
from itertools import chain
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile

import torch

if __package__:
    from . import learn
else:
    import learn

if __package__ and "." in __package__:
    from .. import expression_engine
else:
    sys.path.insert(0, str(learn.ROOT))
    try:
        import expression_engine
    finally:
        sys.path.pop(0)


# Model.__call__ supplies only the scores. Reuse the frozen decoder, including
# its input checks, pointer semantics and declines, without a second rule set.
predict = learn.predict
BINARY = expression_engine.BINARY
TOLERANCE = 1e-4
MANIFEST = "93f121c266555dc4c6a9e4d0ba62bc09b6ecd7002ea84f5c42ba214130a285f0"
# Sorted vocabulary JSON followed by the float32 parameters in registration order.
PINS = {
    ("words", 11): "dcb70ac7b16cfa53bd70753f0a9ed3fbe188c929521250cbcf7bd11983b90ce7",
    ("words", 23): "035524205d350c8c22938f7e326d40671102a8803be6c3c886cc9cf4b929e653",
    ("words", 47): "0ac3659794dac7789f2fdc26652c9bb47a5e99c9a17b93a9016b9fca497b8f89",
    ("shape", 11): "f11d3fc7a65a08dc59c62fdcb84168ea356e83ef91752b27cfb9b117cbb7633f",
    ("shape", 23): "ceb16d74d51e6fb08fb8c40723fd116e246af779302cc4f8ec28b5cc0127e3d8",
    ("shape", 47): "db87f130fb2b37468e19bf4123a93bcc3da7c837b593afd119c96bcbd932741a",
}
Weights = c.c_float * 9545
Sentence = c.c_uint8 * 96


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("intents", c.c_float * 5),
                ("pointers", (c.c_float * 4) * 32)]


def stamp():
    return Path.home()/".cache"/"corollary"/"choice"/(expression_engine._key()+".json")


def receipt():
    sources = ("owner_choice/learn.py", "owner_choice/native.py", "owner_choice/native_cost.py",
               "train_owners.py", "operation_program.py", "expression_engine.py",
               "rust_executor/src/lib.rs", "rust_executor/src/choice.rs",
               "rust_executor/src/quantity.rs")
    hashes = {f: sha256((learn.ROOT/f).read_text(encoding="utf8").encode()).hexdigest()
              for f in sources}
    return json.dumps(dict(version=1, checkout=expression_engine._key(), manifest=MANIFEST,
                           binary=sha256(BINARY.read_bytes()).hexdigest(), sources=hashes,
                           python=platform.python_version(), torch=torch.__version__),
                      sort_keys=True).encode()


def manifest():
    text = (learn.DIRECTORY.parent/"choice_training.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != MANIFEST:
        raise ValueError("Changed choice training manifest")
    return json.loads(text)


def _reference(arm, seed):
    if type(arm) is not str or type(seed) is not int or (arm, seed) not in PINS:
        raise ValueError("Unknown choice reader")
    name = f"{arm}-{seed}.pt"
    expected = manifest()["checkpoints"][name]["sha256"]
    if sha256((learn.DIRECTORY/name).read_bytes()).hexdigest() != expected:
        raise ValueError("Changed choice checkpoint")
    return learn.load(arm, seed)


def _parameters(model, arm, seed):
    if type(model) is not learn.Reader or model.training or model.arm != arm:
        raise ValueError("Expected frozen choice reader")
    gru = ((72, 18), (72, 24), (72,), (72,))
    shapes = ((158, 16), *gru, *gru, (5, 96), (5,), (4, 48), (4,))
    data = bytearray()
    for p, shape in zip(model.parameters(), shapes, strict=True):
        if p.requires_grad or p.shape != shape or p.dtype != torch.float32 or p.device.type != "cpu":
            raise ValueError("Expected frozen float32 CPU model")
        data.extend(p.numpy().tobytes())
    digest = sha256(json.dumps(model.vocab, sort_keys=True).encode())
    digest.update(data)
    if len(data) != c.sizeof(Weights) or digest.hexdigest() != PINS[arm, seed]:
        raise ValueError("Changed choice weight, vocabulary or seed")
    return Weights.from_buffer_copy(data)


def _close(scores):
    top, second = sorted(scores, reverse=True)[:2]
    return top - second <= 2*TOLERANCE


class _Native:
    def __init__(self, arm, seed):
        self.reference = _reference(arm, seed)
        self.weights = _parameters(self.reference, arm, seed)
        self.vocab, self.arm = self.reference.vocab, arm
        self.call = c.CDLL(str(BINARY.resolve(strict=True))).corollary_choice_v1
        self.call.argtypes = [c.POINTER(Weights), c.POINTER(Sentence)]
        self.call.restype = Scores
        self.calls = self.fallbacks = 0

    def logits(self, ids, features):
        if (ids.shape != (1, 32) or features.shape != (1, 32, 2)
                or any(t.device.type != "cpu" or t.dtype != torch.long for t in (ids, features))):
            raise ValueError("Unexpected choice input layout")
        words = ids[0].tolist()
        # bytes() rejects negative and oversized integers before ctypes can wrap them.
        data = bytes(words) + bytes(features.flatten().tolist())
        raw = self.call(c.byref(self.weights), c.byref(Sentence.from_buffer_copy(data)))
        if raw.status:
            raise ValueError("Rejected choice input")
        n = words.index(0) if 0 in words else 32
        active = chain(raw.intents, chain.from_iterable(raw.pointers[:n]))
        if (not all(math.isfinite(x) and abs(x) <= 64*97 for x in active)
                or any(x != -1e4 for x in chain.from_iterable(raw.pointers[n:]))):
            raise ValueError("Invalid choice scores or mask")
        return (torch.frombuffer(raw.intents, dtype=torch.float32).view(1, 5),
                torch.frombuffer(raw.pointers, dtype=torch.float32).view(1, 32, 4))

    def __call__(self, ids, features):
        self.calls += 1
        try:
            scores, pointers = self.logits(ids, features)
            if not _close(scores[0].tolist()) and not any(map(_close, pointers[0].T.tolist())):
                return scores, pointers
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            pass
        self.fallbacks += 1
        return self.reference(ids, features)


def load(arm, seed):
    """Require local qualification before loading the DLL. No implicit enablement."""
    try:
        with stamp().open("rb") as approval:
            approved = approval.read(4096) == receipt()
    except OSError:
        approved = False
    if not approved:
        raise RuntimeError("Missing or stale native choice qualification")
    return _Native(arm, seed)


def qualify():
    if __package__:
        from .native_cost import compare, samples
    else:
        from native_cost import compare, samples

    # A failed recheck must not authorize a new loader with an older receipt.
    path = stamp()
    path.unlink(missing_ok=True)
    start = receipt()
    cases = samples()
    checks = {f"{arm}-{seed}": compare(_Native(arm, seed), cases) for arm, seed in PINS}
    if receipt() != start:
        raise ValueError("Choice files changed during qualification")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(start)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return checks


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
        print("Disabled native choice for new readers.")
