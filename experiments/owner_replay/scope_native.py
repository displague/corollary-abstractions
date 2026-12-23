"""Opt-in Rust forward pass for the six frozen inventory-property readers.

Require an existing owner_choice.native approval and qualify each fit in
memory on synthetic lines. No new approval is written. Expect at most 1e-4
drift and identical guarded intent, padding and role decisions. The scope
labels have different meanings, so reuse only the ABI and score guard.
"""
import ctypes as c
from hashlib import sha256
import json
import math
from random import Random

import torch

from experiments.owner_choice import learn, native
from . import scope_fit


MANIFEST = "633320a7d824b851a9b98c23290ecb655726696e86f41798d978c78a38fb13d4"
# As for choice, hash sorted vocabulary JSON followed by the parameters
# in registration order. The inventory-property fits have their own pins.
PINS = {
    "words-11": "bd759c423dfc03dc9198fafb3c6ee6a5087c4f9c4ca86f651c17141fc96c4240",
    "words-23": "df3dd0ae8cccd554c572e27913c3c10391c1ad3938bdd1c1bd1bb76f1ac6a002",
    "words-47": "e2d2486316378a288471764d761a0fcd6c10db95b0aae7355f728ca7331450a0",
    "shape-11": "6a1bc13ff4c089c5c4510a9963309cdfba825d2001f6abda1eae0ec4b85db99c",
    "shape-23": "840443edffbc634885796f3e835432bc1dc1bc99989e7396f21fca6379bf9690",
    "shape-47": "0afe6ad440fba3c4853c8294c7d549de054597cf52621b127322d39408007451",
}


def _approval():
    try:
        with native.stamp().open("rb") as stamp:
            stored = stamp.read(4096)
        current = native.receipt()
    except OSError as exc:
        raise RuntimeError("Missing native choice qualification") from exc
    if stored != current:
        raise RuntimeError("Stale native choice qualification")
    if sha256(scope_fit.MANIFEST.read_text(encoding="utf8").encode()).hexdigest() != MANIFEST:
        raise ValueError("Changed inventory-property manifest")
    return current


def _weights(model, key):
    if (type(model) is not learn.Reader or model.training or key not in PINS
            or model.arm != key.partition("-")[0]):
        raise ValueError("Unexpected scope model")
    gru = ((72, 18), (72, 24), (72,), (72,))
    shapes = ((158, 16), *gru, *gru, (5, 96), (5,), (4, 48), (4,))
    data = bytearray()
    for p, shape in zip(model.parameters(), shapes, strict=True):
        if p.requires_grad or p.shape != shape or p.dtype != torch.float32 or p.device.type != "cpu":
            raise ValueError("Expected frozen float32 CPU model")
        data.extend(p.numpy().tobytes())
    digest = sha256(json.dumps(model.vocab, sort_keys=True).encode())
    digest.update(data)
    if len(data) != c.sizeof(native.Weights) or digest.hexdigest() != PINS[key]:
        raise ValueError("Changed scope parameters, vocabulary or seed")
    return native.Weights.from_buffer_copy(data)


class _Scope(native._Native):
    """Inherit native logits, input validation, near-tie guard and fallback."""
    def __init__(self, reference, weights, call):
        self.reference = reference
        self.vocab, self.arm = reference.vocab, reference.arm
        self.weights, self.call = weights, call
        self.calls = self.fallbacks = 0


def probes():
    rng = Random(23109)
    alphabet = ("Zûn", "fits", "9", "?", "s", ",", "the", "will", "current", "up", "𐐀")
    return ["", "x " * 32, "Ozu’s easel holds ٤ pen nibs.", "0", "Which curls are ripe?",
            *(" ".join(rng.choices(alphabet, k=n)) for n in range(1, learn.WIDTH))]


@torch.inference_mode()
def compare(model, lines, *, _capture=None):
    """Measure raw drift and real guarded predictions, independent of past calls."""
    stats = dict(inputs=0, skipped=0, mask_mismatches=0, max_intent_error=0., max_pointer_error=0.,
                 raw_intent_mismatches=0, raw_pointer_mismatches=0,
                 guarded_intent_mismatches=0, guarded_pointer_mismatches=0)
    calls, retries = model.calls, model.fallbacks
    for line in lines:
        stats["inputs"] += 1
        tokens = learn.tokenize(line)
        if not 0 < len(tokens) < learn.WIDTH:
            stats["skipped"] += 1
            continue
        ids, flags = (torch.tensor([t]) for t in learn.encode(tokens, model.vocab, model.arm))
        expected = model.reference(ids, flags)
        raw = model.logits(ids, flags)
        guarded = model(ids, flags)
        pad = ids.eq(learn.PAD).unsqueeze(-1)
        for _, pointers in (expected, raw, guarded):
            stats["mask_mismatches"] += int((pointers.eq(-1e4) != pad).sum())
        for label, a, b, g in zip(("intent", "pointer"), expected, raw, guarded, strict=True):
            error = (a-b).abs().max().item()
            if not math.isfinite(error) or error > native.TOLERANCE or not g.isfinite().all():
                raise ValueError(f"Excessive scope {label} drift")
            name = f"max_{label}_error"
            stats[name] = max(stats[name], error)
            target = a.argmax(1)
            for path, output in (("raw", b), ("guarded", g)):
                stats[f"{path}_{label}_mismatches"] += int((target != output.argmax(1)).sum())
        if _capture is not None:
            _capture(ids, flags, expected)
    stats.update(calls=model.calls - calls, retries=model.fallbacks - retries)
    if (stats["calls"] != stats["inputs"] - stats["skipped"] or stats["mask_mismatches"]
            or stats["guarded_intent_mismatches"] or stats["guarded_pointer_mismatches"]):
        raise ValueError("Scope guard, mask or call count mismatch")
    return stats


def load_all(directory=scope_fit.DIRECTORY):
    """Load and validate the entire roster. Leave counters free of probe calls."""
    start = _approval()
    refs = scope_fit.load(directory)
    if set(refs) != PINS.keys():
        raise ValueError("Incomplete scope roster")
    weights = {k: _weights(m, k) for k, m in refs.items()}
    if _approval() != start:
        raise RuntimeError("Native choice approval changed during loading")
    call = c.CDLL(str(native.BINARY.resolve(strict=True))).corollary_choice_v1
    call.argtypes = [c.POINTER(native.Weights), c.POINTER(native.Sentence)]
    call.restype = native.Scores
    models = {k: _Scope(m, weights[k], call) for k, m in refs.items()}
    lines = probes()
    for model in models.values():
        model.qualification = compare(model, lines)
        if model.qualification["calls"] <= model.qualification["retries"]:
            raise ValueError("No successful native scope calls")
        model.calls = model.fallbacks = 0
    if _approval() != start:
        raise RuntimeError("Native choice approval changed during qualification")
    return models


if __name__ == "__main__":
    torch.set_num_threads(1)
    print(json.dumps({k: m.qualification for k, m in load_all().items()}, sort_keys=True, indent=2))
