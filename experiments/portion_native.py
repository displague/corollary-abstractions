"""Auditable forward replacement for a frozen three-vote portion panel."""
from collections import Counter
from copy import deepcopy
import ctypes as c
from pathlib import Path

import torch

import portion_chat as chat
import quantity_native
from portion_chat import fit


TOLERANCE = 1e-4
_IDS = c.c_uint32 * 40


class _Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("action", c.c_float*7), ("roles", (c.c_float*4)*40)]


def _pack(model):
    return pack_convolutions(model, fit.Reader, 21371, 24)


def pack_convolutions(model, reader, fixed, width):
    """Trusted reader class supplies the entire layout apart from vocabulary size."""
    rows = len(model.vocab)+2
    if (type(model) is not reader or not 2 <= rows <= 8192
            or sorted(model.vocab.values()) != list(range(2, rows))
            or any(type(v) is not int for v in model.vocab.values())
            or model.embed.padding_idx != 0 or model.embed.max_norm is not None):
        raise ValueError("Unexpected portion reader")
    with torch.device("meta"):
        expected = reader(model.vocab)
    if tuple(model._modules) != tuple(expected._modules):
        raise ValueError("Unexpected portion layers")
    for real, want in zip(model.modules(), expected.modules(), strict=True):
        if (type(real) is not type(want) or real.training or real._buffers or real._forward_hooks
                or real._forward_pre_hooks or real._compiled_call_impl or "forward" in vars(real)
                or real.extra_repr() != want.extra_repr()):
            raise ValueError("Unexpected portion layer")
    data = []
    for (name, param), (key, target) in zip(model.named_parameters(), expected.named_parameters(), strict=True):
        if (name != key or param.shape != target.shape or param.device.type != "cpu"
                or param.requires_grad or param.dtype != torch.float32 or param.layout != torch.strided
                or not (param.abs() <= 64).all()):
            raise ValueError("Invalid portion parameter")
        data.append((param.movedim(0, -1) if param.ndim == 3 else param).flatten())
    weights = torch.cat(data).contiguous()
    if weights.numel() != fixed+width*rows or weights[:width].any():
        raise ValueError("Unexpected portion layout")
    return weights


def _winner(values):
    best = max(values)
    others = list(values)
    choice = others.index(best)
    del others[choice]
    if best-max(others) <= 2*TOLERANCE:
        return None
    return choice


class Guarded:
    """Private snapshot. A close call in any head reruns the entire original vote."""
    panel_type = chat.Panel
    labels = fit
    dimensions = (40, 7, 4)
    pack = staticmethod(_pack)
    symbol = "corollary_portion_v1"
    scores = _Scores

    @torch.inference_mode()
    def __init__(self, panel, library):
        if (Path(library).resolve() != quantity_native.BINARY.resolve()
                or not quantity_native.stamp().is_file()
                or quantity_native.stamp().read_bytes() != quantity_native.receipt()):
            raise ValueError("Qualify the local quantity build before loading")
        if (type(panel) is not self.panel_type or panel.arm not in fit.ARMS
                or len(panel.models) != 3 or torch.is_autocast_enabled("cpu")
                or any(m.vocab != panel.models[0].vocab for m in panel.models)
                or (self.labels.WIDTH, len(self.labels.ACTIONS), len(self.labels.LINKS)) != self.dimensions
                or torch.nn.modules.module._global_forward_hooks
                or torch.nn.modules.module._global_forward_pre_hooks):
            raise ValueError("Expected three frozen CPU readers")
        self.reference = deepcopy(panel)
        self._weights = [self.pack(m) for m in self.reference.models]
        self.bytes = sum(w.numel()*4 for w in self._weights)
        fn = getattr(c.CDLL(str(Path(library).resolve(strict=True))), self.symbol)
        fn.argtypes = [c.c_void_p, c.c_size_t, c.POINTER(c.c_uint32), c.c_size_t]
        fn.restype = self.scores
        self._call = fn
        if not fn(None, 0, None, 0).status:
            raise ValueError("Invalid native contract")
        self.errors = [0.0]*3
        self.calls = self.retries = self.failures = 0
        self.audit = True
        words = list(panel.models[0].vocab)+["<unknown>"]
        for n in (1, 2, 9, 17, 40):
            self(tuple(chat.NUM if k % 4 == 0 else words[(k*37+n) % len(words)] for k in range(n)))
        if self.failures:
            raise ValueError("Native qualification failed")
        self.qualification = dict(calls=self.calls, retries=self.retries, max_errors=self.errors)
        self.errors = [0.0]*3
        self.calls = self.retries = 0

    def _compare(self, i, ids, scores):
        a, r = self.reference.models[i](torch.tensor([ids]))
        actual = torch.frombuffer(scores, dtype=torch.float32, offset=4)
        error = (actual-torch.cat((a.flatten(), r.flatten()))).abs().max().item()
        if not error < TOLERANCE:
            raise ValueError(f"Unexpected logit drift {error}")
        self.errors[i] = max(self.errors[i], error)

    @torch.inference_mode()
    def __call__(self, seq):
        if torch.is_autocast_enabled("cpu"):
            raise ValueError("Expected CPU float32")
        self.calls += 1
        panel = self.reference
        ids = fit.encode(seq, panel.models[0].vocab, panel.arm)
        raw = _IDS(*ids)
        positions = [i for i, w in enumerate(seq) if w == chat.NUM]
        votes = []
        for i, weights in enumerate(self._weights):
            try:
                scores = self._call(weights.data_ptr(), weights.numel(), raw, len(ids))
            except (OSError, c.ArgumentError):
                scores = None
            if scores is None or scores.status:
                self.failures += 1
                return panel(seq)
            if self.audit:
                self._compare(i, ids, scores)
            action = _winner(scores.action)
            links = tuple(_winner(scores.roles[j]) for j in positions)
            if action is None or None in links:
                if self.audit:
                    continue
                break
            votes.append(chat.Decision(self.labels.ACTIONS[action],
                                       tuple(self.labels.LINKS[j] for j in links)))
        if len(votes) != 3:
            self.retries += 1
            return panel(seq)
        winner, n = Counter(votes).most_common(1)[0]
        return winner if n >= 2 else chat.Decision("unclear")
