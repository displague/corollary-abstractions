"""Qualified Rust majority decisions for three frozen observer fits. See VOTE.md."""
import ctypes as c
from itertools import chain

from experiments.owner_choice import learn, native
from . import observer, observer_model as model


Weights = native.Weights * 3


class Votes(c.Structure):
    _fields_ = [("status", c.c_int32), ("choices", c.c_uint8 * 5)]


def decode(result, active, *, acts=model.fit.ACTS, reading=model.Reading):
    if result.status or not 2 <= active <= learn.WIDTH:
        raise ValueError("Invalid vote status or input length")
    intent, *roles = (None if n == 255 else n for n in result.choices)
    if ((intent is not None and intent >= len(acts))
            or any(n is not None and n >= active for n in roles)):
        raise ValueError("Decision out of range")
    return reading(None if intent is None else acts[intent], *roles)


class Fused:
    def __init__(self, reference, weights, call, *, acts=model.fit.ACTS, reading=model.Reading):
        self.reference = reference
        self.acts, self.reading = acts, reading
        self.weights, self.call = weights, call
        self.vocab, self.arm = reference.vocab, reference.arm
        self.calls = self.fallbacks = 0

    def __call__(self, tokens):
        if not 0 < len(tokens) < learn.WIDTH:
            return self.reading(*(None,)*5)
        self.calls += 1
        try:
            ids, flags = learn.encode(tokens, self.vocab, self.arm)
            data = bytes(ids) + bytes(chain.from_iterable(flags))
            sentence = native.Sentence.from_buffer_copy(data)
            return decode(self.call(self.weights, sentence), len(tokens)+1, acts=self.acts, reading=self.reading)
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            self.fallbacks += 1
            return self.reference(tokens)


def compare(panel, lines):
    count = 0
    start, retries = panel.calls, panel.fallbacks
    for line in lines:
        tokens = learn.tokenize(line)
        if panel(tokens) != panel.reference(tokens):
            raise ValueError("Changed guarded observer decision")
        count += int(0 < len(tokens) < learn.WIDTH)
    calls = panel.calls - start
    fallbacks = panel.fallbacks - retries
    if calls != count or calls <= fallbacks:
        raise ValueError("Missing native observer work")
    return dict(calls=calls, retries=fallbacks)


def panels():
    """Load all six approved single fits, then qualify both panels in this process."""
    return qualify_panels(model.qualified(), learn.ARMS)


def qualify_panels(models, arms, *, acts=model.fit.ACTS, reading=model.Reading):
    model.approval()
    if (c.sizeof(Weights) != 114540 or c.sizeof(native.Sentence) != 96
            or c.sizeof(Votes) != 12 or native.TOLERANCE != 1.e-4):
        raise ValueError("Vote contract changed")
    call = c.CDLL(str(native.BINARY.resolve(strict=True))).corollary_choice_vote_v1
    call.argtypes = [c.POINTER(Weights), c.POINTER(native.Sentence)]
    call.restype = Votes
    result = {}
    for arm in arms:
        voters = [models[f"{arm}-{seed}"] for seed in learn.SEEDS]
        reference = model.Panel([m.reference for m in voters], acts=acts, reading=reading)
        panel = Fused(reference, Weights(*(m.weights for m in voters)), call, acts=acts, reading=reading)
        panel.qualification = compare(panel, model.scope_native.probes())
        panel.calls = panel.fallbacks = 0
        result[arm] = (model.Panel(voters, acts=acts, reading=reading), panel)
    model.approval()
    return result


class Factory:
    """Share qualified readers across experiments. Give each Chat its own history."""
    def __init__(self):
        try:
            self.panel = panels()["words"][1]
        except (AttributeError, OSError, ValueError, c.ArgumentError):
            # A missing native back end can use Python. A changed checkpoint
            # must still pass the independent ledger check on that path.
            fits = model.load()
            self.panel = model.Panel([fits[f"words-{s}"] for s in learn.SEEDS])
        self.sparse = model.Sparse()

    def __call__(self):
        return observer.Candidate(self.panel, self.sparse)
