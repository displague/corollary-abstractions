"""Opt-in CPU scoring on the batch-one linked tensors. See ROLE-NATIVE.md."""
from copy import deepcopy
import ctypes as c
from pathlib import Path

import torch
from torch import nn

if __package__:
    from . import role_kernel as kernel
else:
    import role_kernel as kernel


roles = kernel.roles
TOLERANCE = 1e-4
ROWS = 1239
WIDTH, SLOTS, F = 128, 10, 12
BODY = (5*(28+32)+2)*32 + 65*32 + (65+33+33+2)*40 + 41*5


class Weights(c.Structure):
    _fields_ = [("rows", c.c_uint32), ("embedding", c.c_float*(ROWS*16)),
                ("body", c.c_float*BODY)]


Panel = Weights*3
Scores = (c.c_float*401)*3


class Input(c.Structure):
    _fields_ = [("length", c.c_uint32), ("start", c.c_uint32), ("count", c.c_uint32),
                ("ids", c.c_int64*WIDTH), ("features", c.c_float*(WIDTH*F)),
                ("positions", c.c_int64*SLOTS), ("edges", c.c_float*(SLOTS*WIDTH))]


_SHAPES = dict(local=(32, 28, 5), context=(32, 32, 5), anchor=(32, 64),
               request=(40, 64), left=(40, 32), right=(40, 32), order=(40, 1),
               head=(4, 40), missing=(1, 40))
_LAYERS = dict(embedding=nn.Embedding, drop=nn.Dropout,
               **{name: nn.Conv1d if len(shape) == 3 else nn.Linear
                  for name, shape in _SHAPES.items()})
_METHODS = {cls: {name: getattr(cls, name) for name in
                  ("forward", "__call__", "_call_impl", "_conv_forward") if hasattr(cls, name)}
            for cls in (roles.Reader, *_LAYERS.values())}


def _pack(model, dst):
    rows = len(model.vocab) + 2
    if (type(model) is not roles.Reader or model.arm != "linked"
            or model._modules.keys() != _LAYERS.keys()
            or any(type(getattr(model, name)) is not cls for name, cls in _LAYERS.items())
            or model.embedding.padding_idx != 0 or model.embedding.max_norm is not None
            or model.embedding.num_embeddings != rows or rows > ROWS
            or model.vocab.get(roles.NUM) != 2
            or any(type(v) is not int for v in model.vocab.values())
            or sorted(model.vocab.values()) != list(range(2, rows))):
        raise ValueError("Expected a linked reader and dense vocabulary")
    for layer in model.modules():
        if (layer.training or layer._buffers or layer._compiled_call_impl is not None
                or layer._forward_pre_hooks or layer._forward_hooks or type(layer) not in _METHODS
                or layer._backward_pre_hooks or layer._backward_hooks
                or any(name in vars(layer) or getattr(type(layer), name) is not fn
                       for name, fn in _METHODS[type(layer)].items())):
            raise ValueError("Expected a standard, uninstrumented reader")
    for conv, d in ((model.local, 1), (model.context, 2)):
        if (conv.kernel_size != (5,) or conv.padding_mode != "zeros" or conv.stride != (1,)
                or conv.padding != (2*d,) or conv.dilation != (d,) or conv.groups != 1):
            raise ValueError("Unexpected role convolution")
    expected = {"embedding.weight": (rows, 16)}
    for name, shape in _SHAPES.items():
        expected[name+".weight"] = shape
        expected[name+".bias"] = (shape[0],)
    params = dict(model.named_parameters())
    if params.keys() != expected.keys():
        raise ValueError("Unexpected role architecture")
    for name, p in params.items():
        if (p.shape != expected[name] or p.layout != torch.strided or p.device.type != "cpu"
                or p.requires_grad or p.dtype != torch.float32 or not (p.abs() <= 64).all()):
            raise ValueError("Invalid role parameter "+name)
    dst.rows = rows
    torch.frombuffer(dst.embedding, dtype=torch.float32)[:rows*16].copy_(model.embedding.weight.flatten())
    body = []
    for name in _SHAPES:
        layer = getattr(model, name)
        body.extend((layer.weight.movedim(0, -1).flatten(), layer.bias))
    torch.frombuffer(dst.body, dtype=torch.float32).copy_(torch.cat(body))


def _input(sample, tensors):
    text, start = sample
    n, count = len(text.words), len(text.values)
    if (type(start) is not int or not 0 <= start < n <= WIDTH or not 2 <= count <= SLOTS
            or torch.is_autocast_enabled("cpu")):
        raise ValueError("Invalid role sample or CPU autocast")
    x = Input(n, start, count)
    specs = ((x.ids, (1, WIDTH), torch.long), (x.features, (1, WIDTH, F), torch.float32),
             (x.positions, (1, SLOTS), torch.long), (x.edges, (1, SLOTS, WIDTH), torch.float32))
    for t, (dst, shape, dtype) in zip(tensors, specs, strict=True):
        if (type(t) is not torch.Tensor or t.shape != shape or t.layout != torch.strided
                or t.dtype != dtype or t.device.type != "cpu" or t.requires_grad):
            raise ValueError("Invalid role tensor")
        # Own the four buffers across the foreign call, including noncontiguous inputs.
        torch.frombuffer(dst, dtype=dtype).view(shape).copy_(t)
    return x


def _compare(actual, expected):
    if (not torch.equal(actual.isneginf(), expected.isneginf())
            or not expected.isfinite().logical_or(expected.isneginf()).all()):
        raise ValueError("Changed role mask or invalid reference")
    delta = (actual - expected).masked_fill(expected.isneginf(), 0.).abs().amax(1)
    if not (delta < TOLERANCE).all():
        raise ValueError(f"Excessive role score error {delta.tolist()}")
    return delta


class _Native:
    def __init__(self, panel, weights, call):
        self.reference = panel._scores
        self._weights, self._call = weights, call
        self._illegal = {k: torch.cat((bad.flatten(), bad.new_zeros(1))).expand(3, -1)
                         for k, (bad, _) in panel.masks.items()}
        self.calls = self.fallbacks = 0

    def _raw(self, sample, tensors):
        x, out = _input(sample, tensors), Scores()
        scores = torch.frombuffer(out, dtype=torch.float32).view(3, 401).fill_(torch.nan)
        if self._call(self._weights, x, out) != 0:
            raise ValueError("Native role scorer rejected buffers")
        illegal = self._illegal[x.count]
        # A loose bound from |parameter| <= 64, features/edges <= 1, 128 tokens.
        # The two convolutions give < 3.5e9, each linked sum < 4.5e11.
        if (not torch.equal(scores.isneginf(), illegal)
                or not torch.equal(scores.abs() <= 2e22, ~illegal)):
            raise ValueError("Invalid role scores or padding")
        return scores

    def __call__(self, sample, tensors):
        self.calls += 1
        try:
            return self._raw(sample, tensors)
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            self.fallbacks += 1
            return self.reference(sample, tensors)


@torch.inference_mode()
def qualify(panel, library):
    """Copy a specialized panel. Check the selected trusted local build before use."""
    module = nn.modules.module
    if (type(panel) is not kernel._Kernel or torch.is_autocast_enabled("cpu")
            or module._global_forward_hooks or module._global_forward_pre_hooks
            or module._global_backward_hooks or module._global_backward_pre_hooks
            or (roles.WIDTH, roles.SLOTS, roles.FEATURES, roles.MISSING) != (WIDTH, SLOTS, F, 400)
            or tuple(m.seed for m in panel.models) != (11, 23, 47)
            or any(m.vocab != panel.models[0].vocab for m in panel.models)):
        raise ValueError("Expected the specialized linked role panel")
    weights = Panel()
    for model, dst in zip(panel.models, weights, strict=True):
        _pack(model, dst)
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_role_v1
    call.argtypes = [c.POINTER(Panel), c.POINTER(Input), c.POINTER(Scores)]
    call.restype = c.c_int32
    if not call(None, None, None) or not call(weights, Input(), Scores()):
        raise ValueError("Native role scorer accepted invalid buffers")
    native = _Native(deepcopy(panel), weights, call)
    drift = torch.zeros(3, dtype=torch.float32, device="cpu")
    probes = ["1 2", "1 xe 2 zo. xe zo?", "4 "*10+"xe "*117+". xe?"]
    probes.extend(" ".join(f"{i} xe" for i in range(k)) + ". xe?" for k in range(2, 11))
    for raw in probes:
        sample = roles.base.prepare(raw)
        x = kernel.features._typed(sample, panel.models[0].vocab)
        drift = torch.maximum(drift, _compare(native._raw(sample, x), native.reference(sample, x)))
    native.qualification_errors = tuple(drift.tolist())
    return native


def _cases(vocab):
    """Deterministic tensor stress, independent of natural-language benchmarks."""
    from dataclasses import replace

    words = sorted(set(vocab)-{roles.NUM}) + ["unknown-a", "unknown-b"]
    text = roles.base.parse("1 2")
    for k in range(2, SLOTS+1):
        for n in (k, 16, 32, 48, 80, WIDTH):
            for start in sorted({0, n//2, n-1}):
                tokens = [words[(179*n + 313*k + start + i % 7) % len(words)] for i in range(n)]
                for i in range(k):
                    tokens[(i*n//k + start) % n] = roles.NUM
                sample = replace(text, words=tuple(tokens), values=tuple(range(k))), start
                yield sample, kernel.features._typed(sample, vocab)


@torch.inference_mode()
def measure(library):
    """Compare both forward implementations on the same prepared tensors."""
    from hashlib import sha256
    from time import perf_counter_ns

    if torch.get_num_threads() != 1:
        raise ValueError("Use a single Torch thread")
    panel = kernel.specialize(kernel.arithmetic.build("words"))
    start = perf_counter_ns()
    native = qualify(panel, library)
    setup_ms = (perf_counter_ns()-start)/1e6
    cases = list(_cases(panel.models[0].vocab))
    drift = torch.zeros(3, dtype=torch.float32, device="cpu")
    linked = distinct = 0
    for sample, tensors in cases:
        ref = panel._scores(sample, tensors)
        scores = native(sample, tensors)
        drift = torch.maximum(drift, _compare(scores, ref))
        distinct += not torch.equal(ref, ref[0].expand_as(ref))
        no_edges = (*tensors[:3], torch.zeros_like(tensors[3]))
        linked += not torch.equal(ref, panel._scores(sample, no_edges))
    if not linked or not distinct:
        raise ValueError("Missing edge or panel sensitivity")
    rounds = []
    arms = (("torch", panel._scores), ("rust", native))
    for phase in range(3):
        times = {key: [] for key, _ in arms}
        for i, case in enumerate(cases):
            result = {}
            for key, method in (arms if (phase+i) % 2 else arms[::-1]):
                start = perf_counter_ns()
                result[key] = method(*case)
                times[key].append(perf_counter_ns()-start)
            drift = torch.maximum(drift, _compare(result["rust"], result["torch"]))
        rounds.append(kernel.features._timing(times))
    if native.fallbacks or native.calls != 4*len(cases):
        raise ValueError("Unexpected retries or missing native calls")
    return dict(cases=len(cases), seeds=roles.SEEDS, manifest=kernel.arithmetic.sources.PINS["third"][0],
                torch=str(torch.__version__), library_sha256=sha256(library.read_bytes()).hexdigest(),
                zero_edges_changed=linked, first_only_changed=distinct, setup_ms=setup_ms,
                qualification=native.qualification_errors, max_errors=drift.tolist(),
                calls=native.calls, retries=native.fallbacks, warm_rounds=rounds)


if __name__ == "__main__":
    import argparse
    import json
    from unittest.mock import patch

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")), \
         patch("socket.socket.connect_ex", side_effect=AssertionError("network")):
        print(json.dumps(measure(args.library), indent=2, allow_nan=False))
