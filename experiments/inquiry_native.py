"""Three ordered inventory Reader gates without tag decisions. See INQUIRY-NATIVE.md."""
from copy import deepcopy
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import torch

import inventory_panel as panel
from inventory_panel import native, reader


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("length", c.c_uint32), ("good", (c.c_float * 2) * 3)]


def _ids(words, model):
    """One inventory_reader.inputs row before tensor construction."""
    if (type(words) not in (list, tuple) or not 1 <= len(words) <= native.WIDTH
            or any(type(w) is not str or not w for w in words)):
        raise ValueError("Expected 1 to 96 nonempty tokens")
    return [1 if reader.number(w) is not None else 2 if model.blind and w.isalpha()
            else model.vocab.get(w, 2) for w in words] + [0]*(native.WIDTH-len(words))


def _logits(model, x, mask):
    # Same operations as Reader.forward through the pooled readout.
    h = model.input(model.embedding(x).transpose(1, 2)).relu().masked_fill(mask, 0)
    for layer in model.layers:
        h = (h + layer(h)).relu().masked_fill(mask, 0)
    return model.good(h.amax(-1))[0].tolist()


@torch.inference_mode()
def _torch(models, ids):
    with torch.autocast("cpu", enabled=False):
        x = torch.tensor([ids], dtype=torch.long, device="cpu")
        mask = (x == 0).unsqueeze(1)
        return [_logits(m, x, mask) for m in models]


def _prepare(models):
    models = tuple(models)
    if len(models) != 3:
        raise ValueError("Expected three inventory readers")
    weights = panel.Weights(*(native._pack(m) for m in models))
    if any(m.vocab != models[0].vocab or m.blind != models[0].blind for m in models):
        raise ValueError("Readers must share a vocabulary and encoding")
    return tuple(deepcopy(m).requires_grad_(False) for m in models), weights


def _votes(pairs):
    return [b > a for a, b in pairs]  # Torch argmax keeps the first on an exact tie.


def typed(models):
    """Freeze three standard CPU readers. Share a single LongTensor and mask."""
    frozen, _ = _prepare(models)
    return _Gates(frozen, None, None)


def _unpack(scores, n):
    if (type(scores) is not Scores or scores.status or scores.length != n
            or any(not abs(v) <= 3e16 for pair in scores.good for v in pair)):
        raise ValueError("Invalid inquiry scores")
    return scores.good


class _Gates:
    def __init__(self, models, weights, call):
        self._models, self._weights, self._call = models, weights, call
        self.calls = self.fallbacks = 0

    def raw(self, words):
        """Return all three reject/permit logit pairs and their executing backend."""
        ids = _ids(words, self._models[0])
        self.calls += 1
        if self._call is None:
            return tuple(tuple(p) for p in _torch(self._models, ids)), "torch"
        try:
            pairs = _unpack(self._call(self._weights, native.Input(*ids)), len(words))
            if any(abs(a-b) <= 2*native.TOLERANCE for a, b in pairs):
                raise ValueError("Uncertain inquiry gate")
            return tuple(tuple(p) for p in pairs), "rust"
        except panel.ERRORS:
            self.fallbacks += 1
            return tuple(tuple(p) for p in _torch(self._models, ids)), "torch"

    def __call__(self, words):
        pairs, _ = self.raw(words)
        return _votes(pairs)


def qualify(models, library):
    """Bind an explicitly supplied, trusted local build for these frozen CPU fits."""
    frozen, weights = _prepare(models)
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_inquiry_v1
    call.argtypes = [c.POINTER(panel.Weights), c.POINTER(native.Input)]
    call.restype = Scores
    if not call(None, None).status or not call(weights, native.Input()).status:
        raise ValueError("Native inquiry accepted invalid buffers")
    errors = [0.] * 3
    for n in native.PROBES:
        ids = [1 + (k*137+n) % (weights[0].rows-1) for k in range(n)] + [0]*(native.WIDTH-n)
        actual = _unpack(call(weights, native.Input(*ids)), n)
        for i, (a, b) in enumerate(zip(actual, _torch(frozen, ids), strict=True)):
            for value, ref in zip(a, b, strict=True):
                delta = abs(value-ref)
                if not delta <= native.TOLERANCE:
                    raise ValueError("Excessive inquiry score error")
                errors[i] = max(errors[i], delta)
    gates = _Gates(frozen, weights, call)
    gates.qualification_errors = tuple(errors)
    return gates


def _cases():
    import observation_capture
    import event_capture
    import event_followup

    for name, capture, rows in (
        ("observation_blind", observation_capture, observation_capture.schedule()),
        ("event_blind", event_capture, event_capture.pairs()),
        ("event_second", event_followup, event_followup.pairs()),
    ):
        yield name, capture.INPUT, [reader.tokens(text) for history in rows for text in history]

    pattern = reader.tokens("If Jo had 12345678 coins and 123456789 cards, how many? unknownnonce one")
    cases = [(pattern * n)[:n] if n % 2 else ("?",)*n for n in range(1, native.WIDTH+1)]
    yield "synthetic", sha256(json.dumps(cases).encode()).hexdigest(), cases


@torch.inference_mode()
def _reference(models, cases, gates):
    """Independent original encoding and complete forward, outside the timed path."""
    expected, drift = [], [0.] * 3
    for words in cases:
        x = reader.inputs([words], models[0].vocab, models[0].blind)
        ids = _ids(words, models[0])
        if ids != x[0].tolist():
            raise ValueError("Changed encoding")
        scores = _unpack(gates._call(gates._weights, native.Input(*ids)), len(words))
        votes = []
        for i, m in enumerate(models):
            good = m(x)[0][0]
            votes.append(bool(good.argmax().item()))
            for value, ref in zip(scores[i], good.tolist(), strict=True):
                delta = abs(value-ref)
                if not delta <= native.TOLERANCE:
                    raise ValueError("Changed raw gate scores")
                drift[i] = max(drift[i], delta)
        expected.append(votes)
    return expected, drift


def _round(arms, cases, expected, phase, repeats):
    times = {name: [] for name, _ in arms}
    for repeat in range(repeats):
        for i, words in enumerate(cases):
            first = (repeat+i+phase) % len(arms)
            for name, method in arms[first:]+arms[:first]:
                start = perf_counter_ns()
                actual = method(words)
                times[name].append(perf_counter_ns()-start)
                if actual != expected[i] or any(type(v) is not bool for v in actual):
                    raise ValueError(f"Changed {name} inquiry votes")
    return {name: dict(median_us=median(t)/1000, p95_us=sorted(t)[(95*len(t)-1)//100]/1000,
                       total_ms=sum(t)/1e6) for name, t in times.items()}


def _controls(models, library):
    # Deterministic final biases with opposite decisions and exact tag ties.
    fits = deepcopy(models)
    with torch.no_grad():
        for i, m in enumerate(fits):
            m.tags.weight.zero_()
            m.tags.bias.zero_()
            m.good.weight.zero_()
            m.good.bias.zero_()
            m.good.bias[i % 2] = 1.
    gates = qualify(fits, library)
    words, expected = ("?",)*96, [False, True, False]
    if gates(words) != expected or gates.fallbacks:
        raise ValueError("Unexpected retry on tied tags")
    malformed = [(), ("?",)*97, ("",), (None,), "abc", None]
    for bad in malformed:
        try:
            gates(bad)
        except ValueError:
            continue
        raise ValueError("Accepted malformed inquiry")
    if gates.calls != 1:
        raise ValueError("Malformed inquiry reached the library")
    for w in gates._weights:
        original = w.body[-102:-100]
        for margin in (0., native.TOLERANCE, 2*native.TOLERANCE, float("nan")):
            w.body[-102:-100] = [0., margin]
            before = gates.fallbacks
            if gates(words) != expected or gates.fallbacks != before+1:
                raise ValueError("Missing atomic inquiry retry")
        w.body[-102:-100] = original
    return dict(rejected_inputs=len(malformed), forced_retries=gates.fallbacks, tag_tie_retries=0)


def measure(library):
    import typed_request

    models = typed_request.models()
    start = perf_counter_ns()
    shared = typed(models)
    second = perf_counter_ns()
    original = panel.qualify(models, library)
    third = perf_counter_ns()
    gates = qualify(models, library)
    setup = dict(typed=(second-start)/1e6, panel=(third-second)/1e6,
                 native=(perf_counter_ns()-third)/1e6)
    packed_retries = 0

    def packed(words):
        """Original panel symbol with matching input packing and no tag copies."""
        nonlocal packed_retries
        ids = _ids(words, original._references[0])
        try:
            result = original._call(original._weights, native.Input(*ids))
            if (type(result) is not panel.Votes or result.status or result.length != len(words)
                    or max(result.gates) > 1):
                raise ValueError("Invalid packed inventory gates")
            return list(map(bool, result.gates))
        except panel.ERRORS:
            packed_retries += 1
            return _votes(_torch(original._references, ids))

    arms = [("typed", shared), ("panel", lambda w: [g for g, _ in original(w)]),
            ("packed", packed), ("native", gates)]
    repeats = 8
    results = {}
    for name, pin, cases in _cases():
        expected, drift = _reference(models, cases, gates)
        old_retries = packed_retries
        before = [(m.calls, m.fallbacks) for m in (original, gates)]
        initial = _round(arms, cases, expected, 0, 1)
        rounds = [_round(arms, cases, expected, phase, repeats) for phase in range(1, 4)]
        calls = (1+3*repeats)*len(cases)
        for (n, f), m in zip(before, (original, gates), strict=True):
            if m.calls-n != calls or m.fallbacks-f == calls:
                raise ValueError("Missing native calls")
        if packed_retries-old_retries == calls:
            raise ValueError("No native packed decisions")
        positive = sum(map(sum, expected))
        results[name] = dict(
            input_sha256=pin, cases=len(cases), tokens=sum(map(len, cases)),
            votes_sha256=sha256(json.dumps(expected).encode()).hexdigest(), max_abs=drift,
            positives=positive, negatives=3*len(cases)-positive, mismatches=0,
            calls_per_method=calls, panel_retries=original.fallbacks-before[0][1],
            packed_retries=packed_retries-old_retries,
            native_retries=gates.fallbacks-before[1][1], initial=initial, warm_rounds=rounds)
    if not all(any(r[key] for r in results.values()) for key in ("positives", "negatives")):
        raise ValueError("Constant decision suffices on this replay")
    return dict(torch=str(torch.__version__), threads=torch.get_num_threads(),
                fits=typed_request.PIN, seeds=reader.SEEDS, warm_repeats=repeats,
                tolerance=native.TOLERANCE, qualification_max_abs=gates.qualification_errors,
                library_sha256=sha256(library.read_bytes()).hexdigest(), setup_ms=setup,
                controls=_controls(models, library), results=results)


if __name__ == "__main__":
    import argparse
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    torch.set_num_threads(1)
    report = json.dumps(measure(opts.library), sort_keys=True, indent=2, allow_nan=False)
    if opts.out:
        with opts.out.open("x", encoding="utf8", newline="\n") as out:
            out.write(report+"\n")
    else:
        print(report)
