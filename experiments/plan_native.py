"""Opt-in joint-plan scorer. Decisions and exact arithmetic remain independently inspectable."""
from copy import deepcopy
import ctypes as c
from math import isfinite
from pathlib import Path

import torch

import plan_chat as chat
from plan_chat import model
from portion_native import pack_convolutions, quantity_native, TOLERANCE, _winner
from quantity_literals import parse


class _Input(c.Structure):
    _fields_ = [("ids", c.c_uint32*64), ("features", c.c_float*(64*8)),
                ("count", c.c_uint32), ("plans", c.c_uint32*(68*4))]

    @classmethod
    def make(cls, row):
        ids, links, options, n = row
        return cls(tuple(ids), tuple(v for r in links for v in r), n,
                   tuple(v for r in options for v in r))


class _Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("logits", c.c_float*68)]


class Guarded:
    @torch.inference_mode()
    def __init__(self, panel, library):
        if (Path(library).resolve() != quantity_native.BINARY.resolve()
                or not quantity_native.stamp().is_file()
                or quantity_native.stamp().read_bytes() != quantity_native.receipt()):
            raise ValueError("Qualify the quantity build before use")
        if (type(panel) is not chat.Panel or panel.view != "full" or len(panel.models) != 3
                or torch.is_autocast_enabled("cpu")
                or any(m.vocab != panel.models[0].vocab for m in panel.models)
                or (model.WIDTH, model.LIMIT, model.SLOTS, len(model.OPS)) != (64, 68, 4, 7)
                or torch.nn.modules.module._global_forward_hooks
                or torch.nn.modules.module._global_forward_pre_hooks):
            raise ValueError("Expected three frozen CPU readers")
        self.reference = deepcopy(panel)
        self._weights = [pack_convolutions(m, model.Reader, 27647, 16) for m in self.reference.models]
        self.bytes = sum(w.numel()*4 for w in self._weights)
        fn = c.CDLL(str(Path(library).resolve(strict=True))).corollary_plans_v1
        fn.argtypes = [c.c_void_p, c.c_size_t, c.POINTER(_Input)]
        fn.restype = _Scores
        self._call = fn
        if not fn(None, 0, None).status:
            raise ValueError("Invalid native contract")
        self.reset()
        self.audit = True
        for seq in ("1 2", "4 boxes of 3 pens for 2 stores", "1 2 3 4"+" word"*60):
            text = parse(seq)
            if self(text) != self.reference(text) or self.failures:
                raise ValueError("Qualification failed")
        self.qualification = self.report()
        self.reset()

    def reset(self):
        self.calls = self.retries = self.failures = self.logits = 0
        self.errors = [0.0]*3

    def report(self):
        return dict(calls=self.calls, retries=self.retries, failures=self.failures,
                    logits=self.logits, errors=self.errors)

    @torch.inference_mode()
    def __call__(self, text):
        if torch.is_autocast_enabled("cpu"):
            raise ValueError("Expected CPU float32")
        self.calls += 1
        panel = self.reference
        row = model.encode(text, panel.models[0].vocab)
        options = model.plans(len(text.values))
        data = _Input.make(row)
        votes = []
        for i, w in enumerate(self._weights):
            try:
                scores = self._call(w.data_ptr(), w.numel(), data)
            except (OSError, c.ArgumentError):
                scores = None
            if (scores is None or scores.status or any(scores.logits[data.count:])
                    or not all(map(isfinite, scores.logits[:data.count]))):
                self.failures += 1
                return panel(text)
            values = scores.logits[:data.count]
            if self.audit:
                ref = panel.models[i](*model.tensors([row]))[0, :data.count]
                actual = torch.tensor(values, dtype=torch.float32)
                error = (actual-ref).abs().max().item()
                self.logits += len(values)
                if not error < TOLERANCE:
                    raise ValueError(f"Unexpected logit drift {error}")
                self.errors[i] = max(self.errors[i], error)
            choice = _winner(values)
            if choice is not None:
                votes.append(options[choice])
        if len(votes) != 3:
            self.retries += 1
            return panel(text)
        return chat.majority(votes, 3)
