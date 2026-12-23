"""Three guarded inventory votes. See INVENTORY-PANEL.md for the comparison."""
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import torch

import count_source as source
from count_source import native, reader


Weights = native.Weights * 3
ERRORS = (ValueError, OverflowError, c.ArgumentError, OSError)


class Votes(c.Structure):
    _fields_ = [("status", c.c_int32), ("length", c.c_uint8), ("gates", c.c_uint8 * 3),
                ("tags", (c.c_uint8 * native.WIDTH) * 3)]


def _unpack(result, n):
    if (type(result) is not Votes or result.status or result.length != n or max(result.gates) > 1
            or any(max(row) > 3 or any(row[n:]) for row in result.tags)):
        raise ValueError("Invalid or uncertain inventory panel")
    return [(bool(gate), row[:n]) for gate, row in zip(result.gates, result.tags, strict=True)]


def _encode(words, model):
    ids = reader.inputs([words], model.vocab, model.blind)[0].tolist()
    return native._input(ids, len(model.vocab)+3)


def _separate(models, words):
    return [source.vote(m, words) for m in models]


class _Panel:
    def __init__(self, fits, call):
        self._references = tuple(m.reference for m in fits)
        self._weights = Weights(*(m.weights for m in fits))
        self._call = call
        self.qualification_errors = tuple(m.qualification_error for m in fits)
        self.calls = self.fallbacks = 0

    def __call__(self, words):
        self.calls += 1
        try:
            x = _encode(words, self._references[0])
            return _unpack(self._call(self._weights, x), len(words))
        except ERRORS:
            self.fallbacks += 1
            return _separate(self._references, words)


def _shared(fits, words):
    """Cheaper Python control. Share encoding and retain the v1 decision guard."""
    x = _encode(words, fits[0].reference)
    result = []
    for m in fits:
        scores = m.call(m.weights, x)
        native._decide(scores, words)
        good, tags = native._arrays(scores)
        result.append((bool(good.argmax()), tags[:len(words)].argmax(1).tolist()))
    return result


def _check_guards(call):
    # Exercise a known clear decision, then ties and close margins in
    # individual voters. In particular the last voter declines.
    weights = Weights()
    x = native.Input(2)
    for i, w in enumerate(weights):
        w.rows = 3
        w.body[-102+i%2] = 1.
        w.body[-4+i] = 1.
    if _unpack(call(weights, x), 1) != [(False, [0]), (True, [1]), (False, [2])]:
        raise ValueError("Incorrect synthetic inventory votes")
    if not call(None, None).status or not call(weights, native.Input()).status:
        raise ValueError("Native inventory panel accepted invalid buffers")
    for i, offset in ((1, -101), (2, -2)):
        for margin in (0., native.TOLERANCE, 2*native.TOLERANCE, float("nan")):
            weights[i].body[offset] = margin
            if not call(weights, x).status:
                raise ValueError("Native inventory panel accepted an unsafe margin")
        weights[i].body[offset] = 1.


def qualify(models, library):
    """Opt in to a trusted local build for three eval fits with identical encoding."""
    models = tuple(models)
    if len(models) != 3:
        raise ValueError("Expected three inventory readers")
    fits = tuple(native.qualify(m, library) for m in models)
    first = fits[0].reference
    if any(m.reference.vocab != first.vocab or m.reference.blind != first.blind for m in fits):
        raise ValueError("Inventory readers must share a vocabulary and encoding")
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_inventory_panel_v1
    call.argtypes = [c.POINTER(Weights), c.POINTER(native.Input)]
    call.restype = Votes
    _check_guards(call)
    panel = _Panel(fits, call)
    # v1 already checked every padded logit against Torch at all probe
    # lengths. Also compare the new entry point on this specific panel.
    vocabulary = ("1", "?", *first.vocab)
    for n in native.PROBES:
        words = tuple(vocabulary[(i*137+n) % len(vocabulary)] for i in range(n))
        result = call(panel._weights, _encode(words, first))
        try:
            expected = _shared(fits, words)
        except ValueError:
            if not result.status:
                raise ValueError("Missed inventory panel retry") from None
        else:
            if _unpack(result, n) != expected:
                raise ValueError("Inventory panel changed a decision")
    return panel


def _texts():
    from count_source_score import capture, INPUT, old
    from inventory_loss import CASES, frozen, public_chat

    pins = {k: v[2] for k, v in public_chat.PINS.items()}
    groups = {k: [q for q, _ in public_chat.cases(k)] for k in pins}
    pins["controls"] = sha256(json.dumps(CASES).encode()).hexdigest()
    if pins["controls"] != frozen()["fresh_sha256"]:
        raise ValueError("Changed inventory controls")
    groups["controls"] = [raw for _, raw, _ in CASES]
    filename = "count_source_blind.json"
    old.pinned(filename, INPUT)
    pins.update(earlier=old.fresh.INPUTS, later=INPUT)
    for name, pairs in (("earlier", old.fresh.schedule()),
                        ("later", capture.pairs(Path(__file__).with_name(filename)))):
        groups[name] = [raw for scene, question in pairs
                        for raw in (scene, question, scene+" "+question)]
    return groups, pins


def _eligible(raw):
    if len(raw) > 600 or not raw.isascii():
        return None
    words = reader.tokens(raw)
    if len(words) <= reader.WIDTH and sum(reader.number(w) is not None for w in words) >= 2:
        return words
    return None


def _round(groups, cpu, fast, panel, phase):
    shared_retries = 0

    def shared(words):
        nonlocal shared_retries
        try:
            return _shared(fast, words)
        except ERRORS:
            shared_retries += 1
            return _separate(cpu, words)

    arms = (("torch", lambda w: _separate(cpu, w)), ("rust", lambda w: _separate(fast, w)),
            ("shared", shared), ("panel", panel))
    elapsed = {k: [] for k, _ in arms}
    coverage = {}
    cursor = phase
    for group, texts in groups.items():
        start = panel.calls, panel.fallbacks, shared_retries
        before = [(m.calls, m.fallbacks) for m in fast]
        digest = sha256()
        eligible = positive = active = foreground = 0
        for raw in texts:
            first = cursor % len(arms)
            cursor += 1
            outputs = {}
            for name, run in arms[first:]+arms[:first]:
                t = perf_counter_ns()
                words = _eligible(raw)
                votes = run(words) if words else None
                dt = perf_counter_ns()-t
                outputs[name] = votes
                if words:
                    elapsed[name].append(dt)
            expected = outputs["torch"]
            if any(v != expected for v in outputs.values()):
                raise ValueError(f"Changed inventory votes in {group}")
            digest.update(json.dumps(expected).encode()+b"\n")
            if expected:
                eligible += 1
                for good, tags in expected:
                    positive += int(good)
                    active += len(tags)
                    foreground += len(tags)-tags.count(0)
        retries = [m.fallbacks-f for m, (_, f) in zip(fast, before, strict=True)]
        if (panel.calls-start[0] != eligible or
                any(m.calls-calls != eligible for m, (calls, _) in zip(fast, before, strict=True))):
            raise ValueError("Missing panel calls")
        coverage[group] = dict(texts=len(texts), eligible=eligible, skipped=len(texts)-eligible,
                               positive_gates=positive, negative_gates=3*eligible-positive,
                               active_tags=active, foreground_tags=foreground,
                               rust_retries=retries, shared_retries=shared_retries-start[2],
                               panel_retries=panel.fallbacks-start[1], mismatches=0,
                               votes_sha256=digest.hexdigest())
    if (not any(row["positive_gates"] for row in coverage.values())
            or not any(row["foreground_tags"] for row in coverage.values())
            or not any(row["eligible"] > row["panel_retries"] for row in coverage.values())):
        raise ValueError("Constant refusal or all-Torch fallback could hide the native path")
    timing = {name: dict(median_us=median(times)/1000, p95_us=sorted(times)[(95*len(times)-1)//100]/1000,
                         total_ms=sum(times)/1e6) for name, times in elapsed.items()}
    return coverage, timing


def _force_retries(cpu, library):
    panel = qualify(cpu, library)
    words = reader.tokens("I have 3 apples and 5 pears.")
    expected = _separate(cpu, words)
    if panel(words) != expected or panel.fallbacks or not any(g for g, _ in expected):
        raise ValueError("Missing clear starting votes")
    for start, stop in ((-150, -100), (-100, None)):
        for gap in (0., native.TOLERANCE, float("nan")):
            panel._weights = Weights.from_buffer_copy(panel._weights)
            w = panel._weights[1].body
            w[start:stop] = [0.]*(len(w[start:stop])-1) + [gap]
            before = panel.fallbacks
            if panel(words) != expected or panel.fallbacks != before+1:
                raise ValueError("Missing or changed forced retry")
            panel._weights[1] = native._pack(cpu[1])
    return panel.fallbacks


def measure(library):
    import inventory_panels as panels

    groups, pins = _texts()
    cpu = panels.load("masked")
    start = perf_counter_ns()
    fast = tuple(native.qualify(m, library) for m in cpu)
    split = perf_counter_ns()
    panel = qualify(cpu, library)
    setup = dict(rust_ms=(split-start)/1e6, panel_ms=(perf_counter_ns()-split)/1e6)
    coverage, _ = _round(groups, cpu, fast, panel, 0)
    rounds = []
    for phase in range(1, 4):
        checked, timing = _round(groups, cpu, fast, panel, phase)
        if checked != coverage:
            raise ValueError("Changed timed results or retry counts")
        rounds.append(timing)
    return dict(torch=str(torch.__version__), threads=torch.get_num_threads(),
                fits=panels.PINS["masked"], inputs=pins, seeds=reader.SEEDS,
                library_sha256=sha256(library.read_bytes()).hexdigest(),
                tolerance=native.TOLERANCE, qualification_max_abs=panel.qualification_errors,
                qualification=setup, forced_retries=_force_retries(cpu, library),
                coverage=coverage, warm_rounds=rounds)


if __name__ == "__main__":
    import argparse
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    torch.set_num_threads(1)
    result = json.dumps(measure(opts.library), sort_keys=True, indent=2, allow_nan=False)
    if opts.out:
        with opts.out.open("x", encoding="utf8", newline="\n") as f:
            f.write(result+"\n")
    else:
        print(result)
