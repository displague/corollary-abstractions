"""In-process qualification for the research panel. No persistent backend setting.

Load only a trusted local release build. The 61,656 parameters are the
complete frozen owner reader, including the unused pointer projection.
The caller retains the weights, text encoding, vote and every decision.
"""
import ctypes as c
import math

import torch

from . import endorsement as policy


WIDTH, DIM, TOLERANCE = 40, 19, 1e-4
Weights = c.c_float * 61656


class Input(c.Structure):
    _fields_ = [("ids", c.c_uint16 * WIDTH), ("flags", (c.c_uint8 * 2) * WIDTH)]


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("intents", c.c_float * DIM)]


def inputs(fields):
    ids, suffix, caps = fields
    if not all(len(f) == WIDTH for f in fields):
        raise ValueError("Invalid width")
    if any(type(i) is not int or not 0 <= i < 593 for i in ids):
        raise ValueError("Bad vocabulary index")
    if any(type(i) is not int or i not in (0, 1) for i in (*suffix, *caps)):
        raise ValueError("Invalid flag")
    return Input(tuple(ids), tuple(zip(suffix, caps, strict=True)))


def confident(scores):
    if len(scores) != DIM or not all(math.isfinite(v) for v in scores):
        return None
    top = sorted(range(DIM), key=scores.__getitem__, reverse=True)
    if scores[top[0]] - scores[top[1]] <= 2*TOLERANCE:
        return None
    return top[0]


def weights(model):
    expected = [(593, 32)] + [(144, 34), (144, 48), (144,), (144,)]*2 + [
        (64, 192), (64,), (19, 64), (19,), (48, 96), (48,), (5, 48), (5,)]
    if model.training or [tuple(p.shape) for p in model.parameters()] != expected:
        raise ValueError("Stance model layout")
    if any(p.dtype != torch.float32 or p.device.type != "cpu" or p.requires_grad
           for p in model.parameters()):
        raise ValueError("Expected frozen CPU weights")
    flat = torch.cat([p.flatten() for p in model.parameters()])
    if not (flat.abs() <= 64).all():
        raise ValueError("Invalid weights")
    return Weights.from_buffer_copy(flat.numpy())


@torch.inference_mode()
def intent_only(model, fields):
    """Drop the unused token pointers. Preserve the backward pass on padding."""
    ids, suffix, caps = (torch.tensor(f) for f in zip(*fields, strict=True))
    flags = torch.stack((suffix, caps), dim=-1).float()
    h = model.gru(torch.cat((model.emb(ids), flags), -1))[0]
    pad = ids.eq(0).unsqueeze(-1)
    pooled = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                        h.masked_fill(pad, 0).sum(1) / pad.logical_not().sum(1)), -1)
    return model.intent(pooled).tolist()


class Panel:
    """Use only these matching lines of this conversation, never future text."""

    def __init__(self, mode):
        if mode not in ("original", "batched", "native"):
            raise ValueError("Unknown stance comparison")
        self.mode = mode
        self.fits = [policy.Stance(seed) for seed in policy.PINS]
        self.calls = self.fallback = 0
        self.binary = None
        if mode == "native":
            from experiments.operation_program import library_path
            self.binary = c.CDLL(str(library_path().resolve(strict=True)))
            self.call = self.binary.corollary_stance_v1
            self.call.argtypes = (c.POINTER(Weights), c.POINTER(Input))
            self.call.restype = Scores
            self.buffers = [weights(fit.model) for fit in self.fits]
            self.validation = self._qualify()
            self.calls = self.fallback = 0

    def _qualify(self):
        drift = 0.
        checked = 0
        for n in (1, 2, 5, 13, 29, 39, 40):
            ids = [1 + (k*137+n)%592 for k in range(n)] + [0]*(WIDTH-n)
            fields = (ids, [int(i > 0 and i % 3 == 0) for i in ids],
                      [int(i > 0 and i % 2 == 0) for i in ids])
            for fit, buffer in zip(self.fits, self.buffers, strict=True):
                scores = self.call(buffer, inputs(fields))
                expected = intent_only(fit.model, [fields])[0]
                delta = max(abs(v-w) for v, w in zip(scores.intents, expected, strict=True))
                if (scores.status or not all(math.isfinite(x) for x in (*scores.intents, *expected))
                        or delta > TOLERANCE):
                    raise ValueError("Stance qualification failed")
                drift = max(drift, delta)
                checked += 1
        if not self.call(None, None).status or not self.call(self.buffers[0], Input()).status:
            raise ValueError("Bad input accepted")
        return dict(checked=checked, max_abs=drift)

    def _vote(self, fit, index, text):
        self.calls += 1
        if index is None:
            self.fallback += 1
            return fit(text)
        return policy.direct(fit.labels[index])

    def _classify(self, fit, i, rows):
        fields = [fit.encode(t, fit.model.vocab) for _, t in rows]
        if self.mode == "batched":
            logits = intent_only(fit.model, fields)
        else:
            logits = []
            for x in fields:
                result = self.call(self.buffers[i], inputs(x))
                logits.append([] if result.status else result.intents)
        return [self._vote(fit, confident(scores), text)
                for (text, _), scores in zip(rows, logits, strict=True)]

    def batch(self, lines):
        if self.mode == "original":
            return [policy.majority([f(text) for f in self.fits]) for text in lines]
        valid = {}
        for i, text in enumerate(lines):
            turn = self.fits[0].request(text)
            if turn and len(turn.quantities) == 1:
                valid[i] = text, turn
        answers = [None]*len(lines)
        if valid:
            votes = [self._classify(f, i, valid.values()) for i, f in enumerate(self.fits)]
            for i, row in zip(valid, zip(*votes, strict=True), strict=True):
                answers[i] = policy.majority(row)
        return answers

    def __call__(self, text):
        return self.batch([text])[0]
