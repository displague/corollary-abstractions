"""Score 1..45 proposals under one shared set of turn flags. See BINDING-NATIVE.md."""
from collections import Counter
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns

import torch

import turn_native as single


LIMIT = 45


class Batch(c.Structure):
    _fields_ = [("count", c.c_uint32), ("length", c.c_uint32),
                ("ids", (c.c_uint16*single.WIDTH)*LIMIT), ("flags", c.c_float*(6*single.WIDTH))]


class Row(c.Structure):
    _fields_ = [("length", c.c_uint32), ("logits", (c.c_float*8)*3)]


Output = Row*LIMIT


def _validate(batch, rows):
    if type(batch) is not list or not 1 <= len(batch) <= LIMIT:
        raise ValueError("Expected 1..45 proposals")
    ids, flags = single._validate(batch[0], None, rows)
    inputs = [ids]
    for item in batch[1:]:
        other, bits = single._validate(item, None, rows)
        if bits != flags:
            raise ValueError("Expected shared token flags")
        inputs.append(other)
    return inputs, flags


@torch.inference_mode()
def _torch(models, inputs, flags):
    with torch.autocast("cpu", enabled=False):
        ids = torch.tensor(inputs, dtype=torch.long, device="cpu")
        bits = torch.tensor([flags], dtype=torch.float32, device="cpu").expand(len(inputs), -1, -1)
        return torch.stack([m(ids, bits) for m in models], dim=1).tolist()


def typed(models):
    frozen, weights = single._prepare(models)
    rows = weights[0].rows
    return lambda batch: _torch(frozen, *_validate(batch, rows))


def _invoke(call, weights, inputs, flags):
    n = len(flags)
    batch = Batch(len(inputs), n)
    for dst, ids in zip(batch.ids, inputs):
        dst[:n] = ids
    batch.flags[:6*n] = [v for row in flags for v in row]
    output = Output()
    if call(weights, batch, output) != 0:
        raise ValueError("Binding call failed")
    return output[:len(inputs)]


def _scores(row, n):
    if (row.length != n or any(not abs(v) <= 4e16 for voter in row.logits for v in voter)):
        raise ValueError("Invalid binding scores")
    return [list(voter) for voter in row.logits]


class _Native:
    def __init__(self, models, weights, call):
        self._models, self._weights, self._call = models, weights, call
        self.calls = self.fallbacks = self.recomputed = 0

    def _raw(self, batch):
        inputs, flags = _validate(batch, self._weights[0].rows)
        return [_scores(r, len(flags)) for r in _invoke(self._call, self._weights, inputs, flags)]

    def __call__(self, batch):
        inputs, flags = _validate(batch, self._weights[0].rows)
        self.calls += len(inputs)
        try:
            rows = _invoke(self._call, self._weights, inputs, flags)
        except (ValueError, OSError, c.ArgumentError, OverflowError):
            self.fallbacks += len(inputs)
            self.recomputed += len(inputs)
            return _torch(self._models, inputs, flags)
        result, reference = [], None
        for i, row in enumerate(rows):
            try:
                scores = _scores(row, len(flags))
                single._guard(scores)
            except (ValueError, OverflowError):
                # Match the original Torch batch shape even if only one proposal
                # is ambiguous. Keep every other successful native proposal.
                if reference is None:
                    reference = _torch(self._models, inputs, flags)
                    self.recomputed += len(inputs)
                self.fallbacks += 1
                scores = reference[i]
            result.append(scores)
        return result


def _compare(actual, expected, drift):
    for a, b in zip(actual, expected, strict=True):
        single._compare(a, b, drift)


def qualify(models, library):
    """Validate the selected trusted local binary before enabling batched execution."""
    frozen, weights = single._prepare(models)
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_binding_v1
    call.argtypes = [c.POINTER(single.Panel), c.POINTER(Batch), c.POINTER(Output)]
    call.restype = c.c_int32
    if not call(None, None, None) or not call(weights, Batch(), Output()):
        raise ValueError("Binding accepted invalid buffers")
    native = _Native(frozen, weights, call)
    drift = [0.]*3
    rows = weights[0].rows
    for (ids, flags), size in zip(single.probes(rows), (1, 2, 3, 6, 10, 15, LIMIT), strict=True):
        inputs = [[1+(v-1+(j if i % 4 == 0 else 0)) % (rows-1) for i, v in enumerate(ids)]
                  for j in range(size)]
        actual = native._raw([(v, flags) for v in inputs])
        _compare(actual, _torch(frozen, inputs, flags), drift)
    native.qualification_errors = tuple(drift)
    return native


@torch.inference_mode()
def measure(models, library, batches):
    """Three balanced passes, each timing the same proposal batches."""
    models, batches = tuple(models), list(batches)
    if not batches or torch.get_num_threads() != 1:
        raise ValueError("Expected proposal batches and one CPU Torch thread")
    baseline = single.typed(models)
    start = perf_counter_ns()
    shared = typed(models)
    middle = perf_counter_ns()
    loop = single.qualify(models, library)
    end = perf_counter_ns()
    native = qualify(models, library)
    setup = dict(typed=(middle-start)/1e6, loop=(end-middle)/1e6, native=(perf_counter_ns()-end)/1e6)
    expected, votes, drift = [], [], [0.]*3
    for batch in batches:
        ref = shared(batch)
        control = [baseline(item) for item in batch]
        _compare(control, ref, drift)
        _compare(native._raw(batch), ref, drift)
        expected.append(ref)
        votes.append([single._decisions(row) for row in ref])
        if [single._decisions(row) for row in control] != votes[-1]:
            raise ValueError("Torch batching changed decisions")

    arms = (("typed", shared), ("loop", lambda group: [loop(item) for item in group]), ("native", native))
    rounds = []
    for phase in range(3):
        times = {k: [] for k, _ in arms}
        for i, batch in enumerate(batches):
            j = (i+phase) % 3
            for name, method in arms[j:]+arms[:j]:
                start = perf_counter_ns()
                actual = method(batch)
                times[name].append(perf_counter_ns()-start)
                _compare(actual, expected[i], drift)
                if [single._decisions(row) for row in actual] != votes[i]:
                    raise ValueError("Different binding proposal decision")
        rounds.append({k: single._timing(v) for k, v in times.items()})
    proposals = sum(map(len, batches))
    for method in (loop, native):
        if method.calls != 3*proposals or not 0 <= method.fallbacks < method.calls:
            raise ValueError("Missing native proposals")
    return dict(cases=len(batches), proposals=proposals, sizes=dict(Counter(map(len, batches))),
                inputs=sha256(json.dumps(batches).encode()).hexdigest(),
                votes=sha256(json.dumps(votes).encode()).hexdigest(),
                drift=drift, setup_ms=setup, calls=native.calls, retries=native.fallbacks,
                recomputed=native.recomputed, loop_retries=loop.fallbacks, rounds=rounds)
