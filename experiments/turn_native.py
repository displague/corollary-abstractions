"""Opt-in three-reader inference on precomputed turn features. See TURN-NATIVE.md."""
from collections import Counter
from copy import deepcopy
import ctypes as c
from hashlib import sha256
import json
from math import exp
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import numpy as np
import torch
from torch import nn

import observation_fit as fit


WIDTH = 96
ROWS = 4096 + 2
BODY = (5*(18+32)+2)*32 + 65*32 + 33*8
TOLERANCE = 1e-4
PROBES = (1, 2, 5, 13, 41, 95, 96)


class Input(c.Structure):
    _fields_ = [("length", c.c_uint32), ("ids", c.c_uint16*WIDTH), ("flags", c.c_float*(6*WIDTH))]


class Weights(c.Structure):
    _fields_ = [("rows", c.c_uint32), ("embedding", (c.c_float*12)*ROWS), ("body", c.c_float*BODY)]


Panel = Weights*3


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("length", c.c_uint32), ("logits", (c.c_float*8)*3)]


_CHILDREN = {
    fit.Reader: dict(lexical=nn.Embedding, local=nn.Conv1d, context=nn.Conv1d, head=nn.Sequential),
    nn.Sequential: {"0": nn.Linear, "1": nn.ReLU, "2": nn.Linear},
    nn.Embedding: {}, nn.Conv1d: {}, nn.Linear: {}, nn.ReLU: {},
}
_METHODS = {cls: {key: getattr(cls, key) for key in
                  ("forward", "__call__", "_call_impl", "state_dict", "_conv_forward", "__iter__")
                  if hasattr(cls, key)} for cls in _CHILDREN}


def _canonical(layer, kind=fit.Reader):
    children = _CHILDREN[kind]
    if (type(layer) is not kind or layer.training or layer._buffers or layer._compiled_call_impl is not None
            or tuple(layer._modules) != tuple(children) or layer._forward_pre_hooks or layer._forward_hooks
            or layer._backward_pre_hooks or layer._backward_hooks or layer._state_dict_hooks
            or layer._state_dict_pre_hooks or any(key in vars(layer) or getattr(kind, key) is not fn
                                                  for key, fn in _METHODS[kind].items())):
        return False
    return all(_canonical(layer._modules[k], cls) for k, cls in children.items())


def _pack(model, packed):
    if (not _canonical(model) or type(model.vocab) is not dict or len(model.vocab) > ROWS-2
            or any(type(k) is not str or type(v) is not int for k, v in model.vocab.items())
            or sorted(model.vocab.values()) != list(range(2, len(model.vocab)+2))):
        raise ValueError("Expected a standard turn reader and dense vocabulary")
    rows = len(model.vocab)+2
    for conv in (model.local, model.context):
        if (conv.kernel_size != (5,) or conv.padding != (2,) or conv.padding_mode != "zeros"
                or conv.stride != (1,) or conv.dilation != (1,) or conv.groups != 1):
            raise ValueError("Unexpected convolution")
    shapes = {"lexical.weight": (rows, 12), "local.weight": (32, 18, 5), "local.bias": (32,),
              "context.weight": (32, 32, 5), "context.bias": (32,), "head.0.weight": (32, 64),
              "head.0.bias": (32,), "head.2.weight": (8, 32), "head.2.bias": (8,)}
    state = model.state_dict()
    if (state.keys() != shapes.keys() or model.lexical.num_embeddings != rows
            or model.lexical.padding_idx != 0 or model.lexical.max_norm is not None):
        raise ValueError("Unexpected turn reader architecture")
    for name, tensor in state.items():
        if (tensor.shape != shapes[name] or tensor.layout != torch.strided or tensor.device.type != "cpu"
                or tensor.dtype != torch.float32 or not (tensor.abs() <= 64).all()):
            raise ValueError("Invalid turn reader parameter "+name)
    packed.rows = rows
    np.ctypeslib.as_array(packed.embedding)[:rows] = state["lexical.weight"].numpy()
    body = []
    for name in ("local", "context", "head.0", "head.2"):
        weight = state[name+".weight"]
        if weight.ndim == 3:
            weight = weight.permute(1, 2, 0)
        body.extend([weight.flatten(), state[name+".bias"]])
    np.ctypeslib.as_array(packed.body)[:] = torch.cat(body).numpy()


def _prepare(models):
    module = nn.modules.module
    models = tuple(models)
    if (len(models) != 3 or module._global_forward_pre_hooks or module._global_forward_hooks
            or module._global_backward_pre_hooks or module._global_backward_hooks):
        raise ValueError("Expected three uninstrumented models")
    weights = Panel()
    for m, w in zip(models, weights):
        _pack(m, w)
        if m.vocab != models[0].vocab:
            raise ValueError("Different turn vocabularies")
    return tuple(deepcopy(m).requires_grad_(False) for m in models), weights


def _validate(ids, flags, rows):
    if flags is None and type(ids) is tuple and len(ids) == 2:
        ids, flags = ids
    if (type(ids) is not list or type(flags) is not list or not 1 <= len(ids) == len(flags) <= WIDTH
            or any(type(i) is not int or not 1 <= i < rows for i in ids)
            or any(type(bits) is not list or len(bits) != 6 or
                   any(type(v) is not float or v not in (0., 1.) for v in bits) for bits in flags)):
        raise ValueError("Expected 1..96 token IDs and six binary features per token")
    return ids, flags


def _input(ids, flags):
    x = Input(len(ids))
    x.ids[:len(ids)] = ids
    x.flags[:6*len(ids)] = [v for row in flags for v in row]
    return x


@torch.inference_mode()
def _torch(models, ids, flags):
    with torch.autocast("cpu", enabled=False):
        x = torch.tensor([ids], dtype=torch.long, device="cpu")
        y = torch.tensor([flags], dtype=torch.float32, device="cpu")
        return [m(x, y)[0].tolist() for m in models]


def typed(models):
    """One shared tensor pair per call, with all three original forward passes."""
    frozen, _ = _prepare(models)
    rows = len(frozen[0].vocab)+2
    return lambda ids, flags=None: _torch(frozen, *_validate(ids, flags, rows))


def _unpack(result, n):
    if (type(result) is not Scores or result.status or result.length != n
            or any(not abs(v) <= 4e16 for row in result.logits for v in row)):
        raise ValueError("Invalid turn panel response")
    return [list(row) for row in result.logits]


def _guard(logits):
    """Guard individual decisions and the mean softmax, including split votes."""
    for left, right in ((0, 2), (2, 8)):
        totals = [0.] * (right-left)
        for row in logits:
            head = row[left:right]
            second, best = sorted(head)[-2:]
            if best-second <= 2*TOLERANCE:
                raise ValueError("Uncertain individual prediction")
            values = [exp(v-best) for v in head]
            scale = 1./sum(values)
            for i, value in enumerate(values):
                totals[i] += value*scale
        runner_up, winner = sorted(totals)[-2:]
        if winner-runner_up <= len(logits)*2*TOLERANCE:
            raise ValueError("Uncertain mean prediction")


class _Native:
    def __init__(self, models, weights, call):
        self._models, self._weights, self._call = models, weights, call
        self.calls = self.fallbacks = 0

    def _raw(self, ids, flags):
        return _unpack(self._call(self._weights, _input(ids, flags)), len(ids))

    def __call__(self, ids, flags=None):
        ids, flags = _validate(ids, flags, len(self._models[0].vocab)+2)
        self.calls += 1
        try:
            logits = self._raw(ids, flags)
            _guard(logits)
            return logits
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            self.fallbacks += 1
            return _torch(self._models, ids, flags)


def probes(rows, lengths=PROBES):
    for n in lengths:
        ids = [1 + (i*137+n) % (rows-1) for i in range(n)]
        flags = [[float(i%3 == 0), float(i%5 == 0), float(i >= n//2),
                  float(i == n//2), float(i == 0), float(i%2)] for i in range(n)]
        yield ids, flags


def _compare(actual, expected, drift):
    for i, (x, y) in enumerate(zip(actual, expected, strict=True)):
        for v, ref in zip(x, y, strict=True):
            delta = abs(v-ref)
            if not delta <= TOLERANCE:
                raise ValueError(f"Excessive turn score error {delta}")
            drift[i] = max(drift[i], delta)


def qualify(models, library):
    """Only for an explicitly chosen trusted local build and frozen CPU fits."""
    frozen, weights = _prepare(models)
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_turn_v1
    call.argtypes = [c.POINTER(Panel), c.POINTER(Input)]
    call.restype = Scores
    if not call(None, None).status or not call(weights, Input()).status:
        raise ValueError("Turn panel accepted invalid buffers")
    native = _Native(frozen, weights, call)
    drift = [0.] * 3
    for ids, flags in probes(weights[0].rows):
        _compare(native._raw(ids, flags), _torch(frozen, ids, flags), drift)
    native.qualification_errors = tuple(drift)
    return native


def _decisions(logits):
    """Independent float32 decisions. Preserve ties as an absent program."""
    x = torch.tensor(logits, dtype=torch.float32, device="cpu")
    good, program = [p.softmax(1) for p in x.split((2, 6), dim=1)]
    rows = []
    for g, p in [*zip(good, program), (good.mean(0), program.mean(0))]:
        best = torch.where(p == p.max())[0]
        rows.append((bool(g[1] > .5), best.item() if len(best) == 1 else None))
    return rows


def _timing(times):
    return dict(median_us=median(times)/1000, p95_us=sorted(times)[(95*len(times)-1)//100]/1000,
                total_ms=sum(times)/1e6)


@torch.inference_mode()
def measure(models, library, examples):
    """Compare the exact same unpadded features under matched validation."""
    models, cases = tuple(models), list(examples)
    if not cases or torch.get_num_threads() != 1:
        raise ValueError("Expected nonempty cases and one Torch thread")
    start = perf_counter_ns()
    shared = typed(models)
    middle = perf_counter_ns()
    rust = qualify(models, library)
    setup = dict(typed=(middle-start)/1e6, native=(perf_counter_ns()-middle)/1e6)
    expected, votes, drift = [], [], [0.] * 3
    for case in cases:
        ref = shared(*case)
        actual = rust._raw(*case)
        _compare(actual, ref, drift)
        expected.append(ref)
        votes.append(_decisions(ref))
    arms = (("typed", shared), ("native", rust))
    rounds = []
    for phase in range(3):
        times = {name: [] for name, _ in arms}
        for repeat in range(2):
            for i, case in enumerate(cases):
                for name, method in (arms if (i+repeat+phase) % 2 else arms[::-1]):
                    start = perf_counter_ns()
                    actual = method(*case)
                    times[name].append(perf_counter_ns()-start)
                    _compare(actual, expected[i], drift)
                    if _decisions(actual) != votes[i]:
                        raise ValueError("Different turn panel decision")
        rounds.append({name: _timing(row) for name, row in times.items()})
    if rust.calls != 6*len(cases) or not 0 <= rust.fallbacks < rust.calls:
        raise ValueError("Missing native calls")
    return dict(cases=len(cases), tokens=sum(len(ids) for ids, _ in cases),
                inputs=sha256(json.dumps(cases).encode()).hexdigest(),
                votes=sha256(json.dumps(votes).encode()).hexdigest(),
                calls=rust.calls, retries=rust.fallbacks, drift=drift,
                qualification_errors=rust.qualification_errors, setup_ms=setup, rounds=rounds,
                admitted=sum(v[-1][0] for v in votes), programs=dict(Counter(str(v[-1][1]) for v in votes)))
