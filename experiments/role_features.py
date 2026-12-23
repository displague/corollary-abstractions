"""Optional shared encoding for frozen arithmetic fits. See ROLE-FEATURES.md."""
from copy import deepcopy
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

if __package__:
    from . import paired_arithmetic as arithmetic
else:
    import paired_arithmetic as arithmetic


roles = arithmetic.roles
WIDTH, SLOTS, F = roles.WIDTH, roles.SLOTS, roles.FEATURES
Labels = c.c_uint8 * WIDTH


class Features(c.Structure):
    _fields_ = [("status", c.c_int32), ("length", c.c_uint32),
                ("body", c.c_float * (WIDTH*(F+SLOTS)))]


def _native(sample, vocab, call):
    text, start = sample
    n, pos = len(text.words), text.positions
    if not (0 <= start < n <= WIDTH and 2 <= len(pos) <= SLOTS):
        raise ValueError("Invalid role input")
    seen = {roles.NUM: 0}
    labels = Labels(*(seen.setdefault(w, i) for i, w in enumerate(text.words, 1)))
    out = call(labels, n, start)
    if type(out) is not Features or out.status or out.length != n:
        raise ValueError("Invalid role feature response")
    # frombuffer keeps the ctypes result alive through all three forwards.
    body = torch.frombuffer(out.body, dtype=torch.float32)
    rows = body[:WIDTH*F].view(WIDTH, F)
    edges = body[WIDTH*F:].view(SLOTS, WIDTH)
    lo, hi = torch.aminmax(body)
    if (not (lo.item() == 0 and hi.item() == 1) or out.body[start*F+6] != 1
            or out.body[(n-1)*F+7] != 1 or rows[n:].count_nonzero()
            or edges[:, n:].count_nonzero() or edges[len(pos):].count_nonzero()):
        raise ValueError("Invalid role features or padding")
    ids = [vocab.get(w, 1) for w in text.words] + [0]*(WIDTH-n)
    positions = list(pos)+[-1]*(SLOTS-len(pos))
    return (torch.tensor([ids], dtype=torch.long), rows.unsqueeze(0),
            torch.tensor([positions], dtype=torch.long), edges.unsqueeze(0))


def _typed(sample, vocab):
    types = (torch.long, torch.float32, torch.long, torch.float32)
    values = roles.encode(sample, vocab, "linked")
    return tuple(torch.tensor([v], dtype=d) for v, d in zip(values, types, strict=True))


def _python(sample, vocab):
    return roles.tensors([sample], vocab, "linked")


class _Shared(arithmetic._Panel):
    def __init__(self, panel, encode):
        models = panel.models
        if (panel.mode not in ("words", "signed") or tuple(m.seed for m in models) != roles.SEEDS
                or torch.get_default_dtype() != torch.float32
                or any(type(m) is not roles.Reader or m.training or m.arm != "linked"
                       or m.vocab != models[0].vocab or m.embedding.weight.device.type != "cpu"
                       or m.embedding.weight.dtype != torch.float32 for m in models)):
            raise ValueError("Expected the three frozen linked CPU fits with one vocabulary")
        super().__init__(panel.mode, deepcopy(models), panel.quorum)
        self._encode = encode
        self.calls = self.fallbacks = 0

    def tensors(self, sample):
        self.calls += 1
        vocab = self.models[0].vocab
        try:
            return self._encode(sample, vocab)
        except (ValueError, OverflowError, OSError, c.ArgumentError):
            self.fallbacks += 1
            return _python(sample, vocab)

    @torch.inference_mode()
    def _decide(self, sample):
        x = self.tensors(sample)
        scores = torch.cat([m(*x) for m in self.models])
        return arithmetic._vote(scores, sample[0].values, signed=self.mode == "signed", quorum=self.quorum)


def share(panel, *, explicit=False):
    """Share one Python encoding, optionally supplying the tensor dtypes."""
    return _Shared(panel, _typed if explicit else _python)


def _check(actual, expected):
    if any(a.dtype != b.dtype or not torch.equal(a, b)
           for a, b in zip(actual, expected, strict=True)):
        raise ValueError("Changed role tensors")


def qualify(panel, library):
    """Opt in to a trusted, local v1 build and check every cell of several probes."""
    if (WIDTH, SLOTS, F) != (128, 10, 12):
        raise ValueError("Changed role dimensions")
    call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_role_features_v1
    call.argtypes = [c.POINTER(Labels), c.c_uint32, c.c_uint32]
    call.restype = Features
    fast = _Shared(panel, lambda sample, vocab: _native(sample, vocab, call))
    if not call(None, 2, 0).status or not call(Labels(), 11, 0).status:
        raise ValueError("Native role encoder accepted invalid inputs")
    vocab = fast.models[0].vocab
    for raw in ("1 2", "2 Ása 3 Zoë. Zoë Ása Zoë?", "4 xe xe. qu qu 5",
                "1 " + "xe "*116 + " 2 3 4 5 6 7 8 9 10. xe qu"):
        sample = roles.base.prepare(raw)
        _check(fast._encode(sample, vocab), _python(sample, vocab))
    return fast


def _timing(samples):
    return {k: dict(median_us=median(v)/1000, p95_us=sorted(v)[(95*len(v)-1)//100]/1000,
                    total_ms=sum(v)/1e6) for k, v in samples.items()}


def _round(groups, panels, phase):
    names = tuple(panels)
    original, *_, fast = panels.values()
    whole = {k: [] for k in names}
    encode = {k: [] for k in names}
    coverage = {}
    for name, texts in groups.items():
        calls, retries = fast.calls, fast.fallbacks
        eligible = proposals = linked = 0
        digest = sha256()
        for raw in texts:
            i = phase % len(names)
            phase += 1
            order = names[i:]+names[:i]
            results = {}
            for key in order:
                start = perf_counter_ns()
                result = panels[key](raw)
                whole[key].append(perf_counter_ns()-start)
                results[key] = result
            ref = results["original"]
            if any(p != ref for p in results.values()):
                raise ValueError("Changed arithmetic proposal")
            digest.update(json.dumps(vars(ref) if ref else None, sort_keys=True).encode()+b"\n")
            proposals += ref is not None
            sample = roles.base.prepare(raw)
            if sample is None:
                continue
            eligible += 1
            tensors = {}
            for key in order:
                panel = panels[key]
                start = perf_counter_ns()
                if panel is original:
                    xs = [roles.tensors([sample], m.vocab, m.arm) for m in original.models]
                else:
                    xs = [panel.tensors(sample)]
                encode[key].append(perf_counter_ns()-start)
                tensors[key] = xs
            expected = tensors["original"][0]
            for group in tensors.values():
                for actual in group:
                    _check(actual, expected)
            linked += bool(expected[3].count_nonzero())
        if fast.calls-calls != 2*eligible or fast.fallbacks != retries:
            raise ValueError("Missing native calls or unexpected reference retry")
        coverage[name] = dict(texts=len(texts), eligible=eligible, linked=linked,
                              proposals=proposals, proposals_sha256=digest.hexdigest(),
                              mismatches=0, retries=fast.fallbacks-retries)
    if not coverage["SVAMP"]["proposals"] or not coverage["SVAMP"]["linked"]:
        raise ValueError("Constant refusal or absent spelling links")
    return coverage, dict(whole=_timing(whole), encoding=_timing(encode))


@torch.inference_mode()
def measure(library):
    import public_chat
    import typed_dialogues as typed

    pairs = typed.pairs()
    groups = dict(SVAMP=[q for q, _ in public_chat.cases("SVAMP")],
                  opening=[a for a, _ in pairs], question=[b for _, b in pairs],
                  joined=[a+" "+b for a, b in pairs])
    original = arithmetic.build("words")
    start = perf_counter_ns()
    shared = share(original)
    middle = perf_counter_ns()
    fast = qualify(original, library)
    setup = dict(shared_ms=(middle-start)/1e6, native_ms=(perf_counter_ns()-middle)/1e6)
    panels = dict(original=original, shared=shared, typed=share(original, explicit=True), native=fast)
    coverage, _ = _round(groups, panels, 0)
    rounds = []
    for phase in range(1, 4):
        evidence, timing = _round(groups, panels, phase)
        if coverage != evidence:
            raise ValueError("Changed timed proposals")
        rounds.append(timing)
    return dict(manifest=arithmetic.sources.PINS["third"][0], seeds=roles.SEEDS,
                torch=str(torch.__version__), python=sys.version.split()[0], threads=torch.get_num_threads(),
                library_sha256=sha256(library.read_bytes()).hexdigest(),
                inputs=dict(SVAMP=public_chat.PINS["SVAMP"][2], typed=typed.INPUT),
                qualification=setup, coverage=coverage, warm_rounds=rounds)


if __name__ == "__main__":
    import argparse
    from unittest.mock import patch

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    opts = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")), \
         patch("socket.socket.connect_ex", side_effect=AssertionError("network")):
        print(json.dumps(measure(opts.library), indent=2, sort_keys=True, allow_nan=False))
