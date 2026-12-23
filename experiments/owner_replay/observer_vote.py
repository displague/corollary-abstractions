"""Qualified Rust majority decisions for three frozen observer fits. See VOTE.md."""
from collections import deque
import ctypes as c
from itertools import chain

import torch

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
    return _compare(panel, lines, panel.reference)


def _compare(panel, lines, expected):
    count = 0
    start, retries = panel.calls, panel.fallbacks
    for line in lines:
        tokens = learn.tokenize(line)
        if panel(tokens) != expected(tokens):
            raise ValueError("Changed guarded observer decision")
        count += int(0 < len(tokens) < learn.WIDTH)
    calls = panel.calls - start
    fallbacks = panel.fallbacks - retries
    if calls != count or calls <= fallbacks:
        raise ValueError("Missing native observer work")
    return dict(calls=calls, retries=fallbacks)


def panels():
    """Load all six approved single fits, then qualify both panels in this process."""
    model.approval()
    return qualify_fits(model.load(), learn.ARMS)


_LAYERS = (learn.Reader, torch.nn.Embedding, torch.nn.GRU, torch.nn.Linear, torch.nn.Linear)
_FORWARDS = tuple(cls.forward for cls in _LAYERS)
_CALL = torch.nn.Module.__call__
_CALL_IMPL = torch.nn.Module._call_impl


def _frozen(fit):
    """Restrict reuse to the uninstrumented CPU Reader and its original layer types."""
    module = torch.nn.modules.module
    if (type(fit) is not learn.Reader or tuple(fit._modules) != ("embedding", "gru", "intent", "pointer")
            or module._global_forward_hooks or module._global_forward_pre_hooks):
        return False
    for layer, cls, forward in zip((fit, *fit._modules.values()), _LAYERS, _FORWARDS, strict=True):
        if (type(layer) is not cls or layer.training or layer._forward_hooks or layer._forward_pre_hooks
                or layer._buffers or (layer is not fit and layer._modules)
                or "forward" in vars(layer) or "_call_impl" in vars(layer)
                or cls.forward is not forward or cls.__call__ is not _CALL or cls._call_impl is not _CALL_IMPL
                or layer._compiled_call_impl is not None):
            return False
    return not any(p.requires_grad or p.dtype != torch.float32 or p.device.type != "cpu"
                   for p in fit.parameters())


class _Checked:
    """One fit's Torch outputs, consumed once in probe order during qualification."""
    def __init__(self, fit):
        if not _frozen(fit):
            raise ValueError("Expected frozen choice reader")
        self.fit = fit
        # Some dictionaries specialize get() for unknown tokens. Encode through
        # the very same object and use a plain copy only to detect mutation.
        self.arm, self.vocab = fit.arm, fit.vocab
        self.snapshot = dict(fit.vocab)
        self.payload = model._weight_bytes(fit)
        self.rows = deque()
        self.sentences = []

    def verify(self):
        if (not _frozen(self.fit)
                or self.fit.arm != self.arm or self.fit.vocab is not self.vocab or self.vocab != self.snapshot
                or model._weight_bytes(self.fit) != self.payload):
            raise ValueError("Fit changed during qualification")

    def capture(self, ids, flags, output):
        self.verify()
        self.sentences.append(bytes(ids[0].tolist()) + bytes(flags.flatten().tolist()))
        self.rows.append((ids.clone(), flags.clone(), tuple(t.clone() for t in output)))

    def __call__(self, ids, flags):
        self.verify()
        if not self.rows:
            raise ValueError("Unexpected panel probe")
        words, features, output = self.rows.popleft()
        if (ids.dtype != words.dtype or flags.dtype != features.dtype
                or not torch.equal(ids, words) or not torch.equal(flags, features)):
            raise ValueError("Panel input changed during qualification")
        return output


def _compare_checked(panel, lines, expected):
    # The native vote and Python comparison encode independently. A stateful
    # vocabulary can change just the native input, even when decisions agree.
    sent, call = [], panel.call

    def record(weights, sentence):
        sent.append(bytes(sentence))
        return call(weights, sentence)

    panel.call = record
    try:
        result = _compare(panel, lines, expected)
    finally:
        panel.call = call
    if any(check.sentences != sent for check in expected.models):
        raise ValueError("Native panel input changed during qualification")
    return result


def qualify_fits(models, arms, *, acts=model.fit.ACTS, reading=model.Reading):
    """Qualify all supplied fits and panels in one pass. Never reuse a native result or retry."""
    checks = {key: _Checked(fit) for key, fit in models.items()}
    fitted = model.qualify_files(models, _checks=checks)
    panels = _qualify_panels(fitted, arms, acts, reading, checks)
    for arm, (individual, panel) in panels.items():
        for seed, voter, weights in zip(learn.SEEDS, individual.models, panel.weights, strict=True):
            check = checks[f"{arm}-{seed}"]
            check.verify()
            if (check.fit is not voter.reference or bytes(voter.weights) != check.payload
                    or bytes(weights) != check.payload):
                raise ValueError("Native weights changed during qualification")
    if any(check.rows for check in checks.values()):
        raise ValueError("Incomplete panel probe comparison")
    return panels


def qualify_panels(models, arms, *, acts=model.fit.ACTS, reading=model.Reading):
    return _qualify_panels(models, arms, acts, reading, None)


def _qualify_panels(models, arms, acts, reading, checks):
    model.approval()
    if (c.sizeof(Weights) != 114540 or c.sizeof(native.Sentence) != 96
            or c.sizeof(Votes) != 12 or native.TOLERANCE != 1.e-4):
        raise ValueError("Vote contract changed")
    call = c.CDLL(str(native.BINARY.resolve(strict=True))).corollary_choice_vote_v1
    call.argtypes = [c.POINTER(Weights), c.POINTER(native.Sentence)]
    call.restype = Votes
    result = {}
    for arm in arms:
        keys = [f"{arm}-{seed}" for seed in learn.SEEDS]
        voters = [models[k] for k in keys]
        reference = model.Panel([m.reference for m in voters], acts=acts, reading=reading)
        panel = Fused(reference, Weights(*(m.weights for m in voters)), call, acts=acts, reading=reading)
        # Only the independent comparison uses the saved Torch scores.
        # Fused.reference stays live for whole-panel retries and subsequent calls.
        lines = model.scope_native.probes()
        if checks is None:
            panel.qualification = compare(panel, lines)
        else:
            expected = model.Panel([checks[k] for k in keys], acts=acts, reading=reading)
            panel.qualification = _compare_checked(panel, lines, expected)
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
