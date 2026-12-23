"""Exact, one-hop observation links. See OBSERVATION-NATIVE.md."""
import ctypes as c
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from struct import Struct
import sys
from threading import Lock
from time import perf_counter_ns

if __package__:
    from .participant_lexicon import _regular
else:
    from participant_lexicon import _regular


WIDTH = 96
CAPACITY = 4096
_EMPTY = frozenset()
_regular_forms = lru_cache(maxsize=CAPACITY)(_regular)


def _validate(terms, split):
    if (type(terms) is not tuple or type(split) is not int or not 0 < split < len(terms) <= WIDTH
            or any(type(w) is not str or not 0 < len(w) <= 600 or not w.isascii()
                   or w.lower() != w for w in terms)):
        raise ValueError("Expected two nonempty sides of lowercase ASCII tokens")


def python(terms: tuple[str, ...], split: int, forms: dict[str, frozenset[str]]) -> list[int]:
    """Mark matches on both sides, including every repeated spelling and punctuation."""
    _validate(terms, split)
    left, right = set(terms[:split]), set(terms[split:])
    hits = left & right
    for side, opposite in ((left, right), (right, left)):
        lemmas = set()
        for w in opposite:
            if roots := forms.get(w):
                lemmas.update(roots)
        for w in side:
            if not lemmas.isdisjoint(forms.get(w, _EMPTY)):
                hits.add(w)
            for variant in _regular_forms(w):
                if variant in opposite:
                    hits.add(w)
                    hits.add(variant)
    return [int(w in hits) for w in terms]


_ROW = Struct("=7H")
Rows = (c.c_uint16 * 7) * WIDTH


class Links(c.Structure):
    _fields_ = [("status", c.c_int32), ("length", c.c_uint32), ("flags", c.c_uint8 * WIDTH)]


class _Spellings(dict):
    """Assign at most 7 * CAPACITY exact labels. Evict the whole namespace together."""

    def __init__(self, forms):
        super().__init__()
        self.forms = forms
        self.ids = {}

    def __missing__(self, word):
        roots = self.forms.get(word, _EMPTY)
        if len(roots) > 3:
            raise ValueError("More than three EWT lemmas")
        labels = [self.ids.setdefault(w, len(self.ids)+1)
                  for w in (word, *_regular(word), *roots)]
        self[word] = row = _ROW.pack(*labels, *([0]*(7-len(labels))))
        return row


class _Native:
    def __init__(self, call, forms):
        self.call = call
        self.words = _Spellings(forms)
        self.lock = Lock()
        self.calls = self.fallbacks = 0

    def _run(self, terms, split, forms):
        n = len(terms)
        with self.lock:
            if forms is not self.words.forms:
                raise ValueError("Different verb table")
            if len(self.words)+n > CAPACITY:
                self.words = _Spellings(forms)
            data = b"".join(map(self.words.__getitem__, terms))
        rows = Rows.from_buffer_copy(data.ljust(c.sizeof(Rows), b"\x00"))
        out = self.call(rows, n, split)
        if type(out) is not Links or out.status or out.length != n:
            raise ValueError("Bad native link response")
        flags = bytes(out.flags)
        if (flags[n:].strip(b"\x00") or flags.strip(b"\x00\x01")
                or (1 in flags[:split]) != (1 in flags[split:])):
            raise ValueError("Bad links or padding")
        return list(flags[:n])

    def __call__(self, terms, split, forms):
        _validate(terms, split)
        self.calls += 1
        try:
            return self._run(terms, split, forms)
        except (ValueError, OSError, OverflowError, c.ArgumentError):
            self.fallbacks += 1
            return python(terms, split, forms)


def qualify(library, forms):
    """Check an explicitly supplied trusted library. Keep forms immutable for its lifetime."""
    if any(type(v) is not frozenset or len(v) > 3 for v in forms.values()):
        raise ValueError("Expected frozen EWT train lemma sets")
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_observation_links_v1
    call.argtypes = [c.POINTER(Rows), c.c_uint32, c.c_uint32]
    call.restype = Links
    if not call(None, 2, 1).status or not call(Rows(), 2, 1).status:
        raise ValueError("Accepted invalid native input")
    probe = {"a": frozenset(("p", "q", "r")), "b": frozenset(("r",)), "c": frozenset(("p",))}
    checker = _Native(call, probe)
    for terms, split in [(("a", "c", "b"), 2), (("x", "x", "?", "?", "x"), 3),
                         (("flies", "farmed", "tying", "fly", "farm", "tie"), 3),
                         (("z",)*95+("v",), 95)]:
        if checker._run(terms, split, probe) != python(terms, split, probe):
            raise ValueError("Changed observation links")
    return _Native(call, forms)


_WRITERS = {
    "event_blind.json": "a176b05d43601f6ac76fe4a08364534a99c0312614a7b822c57cd60e3b607c92",
    "event_second.json": "06d6cd26e399e85c3d01057fd1815e2f1957a1193328b7ac732a102eedfe5343",
}


def _cases():
    if __package__:
        from .event_roles import tokens
    else:
        from event_roles import tokens

    for name, pin in _WRITERS.items():
        data = Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n")
        if sha256(data).hexdigest() != pin:
            raise ValueError(f"Changed {name}")
        cases = []
        for row in json.loads(data):
            for a, b in row["conversations"]:
                left, right = tokens(a.lower()), tokens(b.lower())
                cases.append((left+right, len(left)))
        yield name, cases
    diverse, repeated = [], []
    for i in range(24):
        # Distinct spellings, with 0, 24 or 48 regular matches per pair.
        words = tuple(chr(97+i)+chr(97+j//26)+chr(97+j%26)+"n" for j in range(48))
        other = tuple(w+("s" if j < (i % 3)*24 else "v") for j, w in enumerate(words))
        diverse.append((words+other, 48))
        sides = [(("!",), ("!",)), (("?",), ("!",)), (("saw", "."), ("see", "?"))]
        left, right = sides[i % 3]
        repeated.append((left*(48//len(left))+right*(48//len(right)), 48))
    yield "diverse", diverse
    yield "repeated", repeated


def _reference(terms, split, forms):
    flags = [0]*len(terms)
    for i, a in enumerate(terms[:split]):
        for j, b in enumerate(terms[split:], split):
            if (a == b or a in _regular(b) or b in _regular(a)
                    or forms.get(a, _EMPTY) & forms.get(b, _EMPTY)):
                flags[i] = flags[j] = 1
    return flags


def _round(cases, expected, forms, fast, phase, repeats):
    systems = [("python", python), ("native", fast)]
    times = {k: [] for k, _ in systems}
    before = fast.calls
    for iteration in range(repeats):
        for i, (terms, split) in enumerate(cases):
            for name, method in systems[::1 if (i+phase+iteration) % 2 else -1]:
                start = perf_counter_ns()
                flags = method(terms, split, forms)
                times[name].append(perf_counter_ns()-start)
                if flags != expected[i]:
                    raise ValueError(f"Changed {name} links")
    if fast.calls-before != len(cases)*repeats or fast.fallbacks:
        raise ValueError("Missing native calls or unexpected retry")
    return {name: dict(median_us=median(t)/1000, p95_us=sorted(t)[(95*len(t)-1)//100]/1000,
                       total_ms=sum(t)/1e6) for name, t in times.items()}


def measure(library):
    if __package__:
        from . import mention_ewt as ewt
    else:
        import mention_ewt as ewt

    forms = ewt.verb_forms()
    repeats = 16
    results = {}
    for name, cases in _cases():
        expected = [_reference(*pair, forms) for pair in cases]
        identity = [[int(w in (terms[split:] if j < split else terms[:split]))
                     for j, w in enumerate(terms)] for terms, split in cases]
        different = sum(a != b for a, b in zip(expected, identity, strict=True))
        if name in _WRITERS and not any(map(any, expected)):
            raise ValueError("Constant zero links suffice")
        start = perf_counter_ns()
        fast = qualify(library, forms)
        setup = (perf_counter_ns()-start)/1e6
        _regular_forms.cache_clear()
        initial = _round(cases, expected, forms, fast, 0, 1)
        rounds = [_round(cases, expected, forms, fast, phase, repeats) for phase in range(1, 4)]
        results[name] = dict(
            pairs=len(cases), tokens=sum(map(len, expected)), nonzero=sum(map(any, expected)),
            changed_without_inflection=different, links_sha256=sha256(bytes(
                v for flags in expected for v in [len(flags), *flags])).hexdigest(),
            setup_ms=setup, initial=initial, warm_rounds=rounds, native_calls=fast.calls,
            mismatches=0, retries=fast.fallbacks)
    return dict(python=sys.version.split()[0], library_sha256=sha256(library.read_bytes()).hexdigest(),
                ewt_train=ewt.PINS["train"], writers=_WRITERS, warm_repeats=repeats, results=results)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    print(json.dumps(measure(parser.parse_args().library), sort_keys=True, indent=2))
