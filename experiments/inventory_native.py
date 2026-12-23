"""Explicit, in-memory qualification of a counted-class CNN. See INVENTORY-NATIVE.md."""
import ctypes as c
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import numpy as np
import torch

from counted_classes import agree
import inventory_reader as reader


WIDTH = 96
ROWS = 512 + 3
BODY = (5 * (12 + 2*24) + 3)*24 + 6*25
TOLERANCE = 1e-4
PROBES = (1, 2, 5, 13, 41, 95, 96)
Input = c.c_uint16 * WIDTH


class Weights(c.Structure):
    _fields_ = [("rows", c.c_uint32), ("embedding", (c.c_float * 12) * ROWS),
                ("body", c.c_float * BODY)]


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("good", c.c_float * 2),
                ("tags", (c.c_float * 4) * WIDTH)]


# Score probes alone cannot detect a hook that fires only on a particular
# input. Pin the original call paths and check the entire module tree.
_CHILDREN = {
    reader.Reader: {"embedding": torch.nn.Embedding, "input": torch.nn.Conv1d,
                    "layers": torch.nn.ModuleList, "good": torch.nn.Linear, "tags": torch.nn.Conv1d},
    torch.nn.ModuleList: {"0": torch.nn.Conv1d, "1": torch.nn.Conv1d},
    torch.nn.Embedding: {}, torch.nn.Conv1d: {}, torch.nn.Linear: {},
}
_METHODS = {
    cls: {name: getattr(cls, name) for name in
          ("forward", "__call__", "_call_impl", "state_dict", "predict", "_conv_forward", "__iter__")
          if hasattr(cls, name)}
    for cls in _CHILDREN
}


def _canonical(layer, cls=reader.Reader):
    children = _CHILDREN[cls]
    if (type(layer) is not cls or layer.training or layer._buffers
            or tuple(layer._modules) != tuple(children) or layer._compiled_call_impl is not None
            or layer._forward_hooks or layer._forward_pre_hooks
            or layer._backward_hooks or layer._backward_pre_hooks
            or layer._state_dict_hooks or layer._state_dict_pre_hooks
            or any(name in vars(layer) or getattr(cls, name) is not original
                   for name, original in _METHODS[cls].items())):
        return False
    return all(_canonical(layer._modules[name], expected) for name, expected in children.items())


def _pack(model):
    module = torch.nn.modules.module
    if (module._global_forward_hooks or module._global_forward_pre_hooks
            or module._global_backward_hooks or module._global_backward_pre_hooks
            or not _canonical(model) or reader.WIDTH != WIDTH
            or type(model.blind) is not bool or type(model.seed) is not int
            or type(model.vocab) is not dict or len(model.vocab) > ROWS-3
            or any(type(k) is not str or type(i) is not int for k, i in model.vocab.items())
            or sorted(model.vocab.values()) != list(range(3, len(model.vocab)+3))):
        raise ValueError("Expected an uninstrumented inventory reader in evaluation mode")
    rows = len(model.vocab)+3
    shapes = {"embedding.weight": (rows, 12)}
    for name, channels, width, dilation in (("input", 12, 5, 1), ("layers.0", 24, 5, 1),
                                          ("layers.1", 24, 5, 2), ("tags", 24, 1, 1)):
        layer = model.get_submodule(name)
        if (layer.dilation != (dilation,) or layer.kernel_size != (width,)
                or layer.padding != ((width//2)*dilation,) or layer.stride != (1,)
                or layer.groups != 1 or layer.padding_mode != "zeros"):
            raise ValueError("Unexpected inventory convolution")
        size = 4 if name == "tags" else 24
        shapes[name+".weight"] = (size, channels, width)
        shapes[name+".bias"] = (size,)
    shapes.update({"good.weight": (2, 24), "good.bias": (2,)})
    state = model.state_dict()
    if (state.keys() != shapes.keys() or model.embedding.max_norm is not None
            or model.embedding.padding_idx != 0 or model.embedding.num_embeddings != rows):
        raise ValueError("Unexpected inventory architecture")
    for name, p in state.items():
        if (p.shape != shapes[name] or p.device.type != "cpu" or p.dtype != torch.float32
                or p.layout != torch.strided or not (p.abs() <= 64).all()):
            raise ValueError("Invalid inventory parameter "+name)
    # Pad only the exported embedding table, never the vocabulary itself.
    packed = Weights(rows)
    np.ctypeslib.as_array(packed.embedding)[:rows] = state["embedding.weight"].numpy()
    body = []
    for key in ("input", "layers.0", "layers.1", "good", "tags"):
        p = state[key+".weight"]
        if key not in ("good", "tags"):
            p = p.permute(1, 2, 0)
        body.extend((p.flatten(), state[key+".bias"]))
    np.ctypeslib.as_array(packed.body)[:] = torch.cat(body).numpy()
    return packed


def _input(ids, rows):
    if (type(rows) is not int or not 3 <= rows <= ROWS or len(ids) != WIDTH
            or any(type(i) is not int or not 0 <= i < rows for i in ids)
            or not ids[0] or (0 in ids and any(ids[ids.index(0):]))):
        raise ValueError("Invalid inventory input or padding")
    return Input(*ids)


def _arrays(scores):
    if scores.status:
        raise ValueError("Invalid native inventory result")
    good = np.frombuffer(scores.good, dtype=np.float32)
    tags = np.frombuffer(scores.tags, dtype=np.float32).reshape(WIDTH, 4)
    # Absolute bound from |w| <= 64, 60 inputs, two 120-input residual
    # layers, then the 24-input readout, with room for float32 rounding.
    if not (np.abs(good) <= 3e16).all() or not (np.abs(tags) <= 3e16).all():
        raise ValueError("Invalid inventory score")
    return good, tags


def _decide(scores, words):
    good, tags = _arrays(scores)
    tags = tags[:len(words)]
    top = np.sort(tags, axis=1)[:, -2:].astype(np.float64)
    if (abs(float(good[0]) - float(good[1])) <= 2*TOLERANCE
            or (top[:, 1] - top[:, 0] <= 2*TOLERANCE).any()):
        raise ValueError("Uncertain inventory gate or tag")
    if good[1] > good[0]:
        return reader.decode(words, tags.argmax(axis=1).tolist())
    return None


@torch.inference_mode()
def _compare(model, ids):
    """Compare every score, including tag biases on inactive positions."""
    expected, per_token = model.reference(torch.tensor([ids]))
    good, tags = _arrays(model.logits(ids))
    ref_good, ref_tags = expected[0].numpy(), per_token[0].T.numpy()
    delta = np.maximum(np.abs(good-ref_good).max(), np.abs(tags-ref_tags).max())
    if not np.isfinite(delta) or float(delta) > TOLERANCE:
        raise ValueError(f"Excessive inventory score error {delta}")
    return (float(delta), int(good.argmax() != ref_good.argmax()),
            int((tags.argmax(1) != ref_tags.argmax(1)).sum()))


class _Native:
    def __init__(self, model, library):
        self.weights = _pack(model)
        # Own a frozen fallback even if the caller later edits its source model.
        self.reference = deepcopy(model).requires_grad_(False)
        self.seed = model.seed
        self.calls = self.fallbacks = 0
        self.call = c.CDLL(str(Path(library).resolve(strict=True))).corollary_inventory_v1
        self.call.argtypes = [c.POINTER(Weights), c.POINTER(Input)]
        self.call.restype = Scores

    def logits(self, ids):
        return self.call(self.weights, _input(ids, self.weights.rows))

    def predict(self, raw):
        if not isinstance(raw, str) or len(raw) > 600 or not raw.isascii():
            return None
        words = reader.tokens(raw)
        if not 1 <= len(words) <= WIDTH or sum(reader.number(w) is not None for w in words) < 2:
            return None
        self.calls += 1
        try:
            ids = reader.inputs([words], self.reference.vocab, self.reference.blind)[0].tolist()
            return _decide(self.logits(ids), words)
        except (ValueError, OverflowError, c.ArgumentError, OSError):
            self.fallbacks += 1
            return self.reference.predict(raw)


def qualify(model, library):
    """Opt in with a trusted release library. No persistent approval or default."""
    native = _Native(model, library)
    if not native.call(None, None).status or not native.call(native.weights, Input()).status:
        raise ValueError("Native inventory reader accepted invalid inputs")
    drift = 0.
    for n in PROBES:
        ids = [1 + (k*137 + n) % (native.weights.rows-1) for k in range(n)]
        delta, _, _ = _compare(native, ids + [0]*(WIDTH-n))
        drift = max(drift, delta)
    native.qualification_error = drift
    return native


def _panel(models, raw):
    votes = [m.predict(raw) for m in models]
    return votes, agree(votes)


def parity(models, natives, texts):
    result = dict(questions=len(texts), nonempty=0, proposal_mismatches=0)
    stats = {m.seed: dict(eligible=0, skipped=0, max_abs=0., raw_gate_mismatches=0,
                          raw_tag_mismatches=0, vote_mismatches=0, retries=0)
             for m in natives}
    before = [(m.calls, m.fallbacks) for m in natives]
    for raw in texts:
        words = reader.tokens(raw)
        expected, proposal = _panel(models, raw)
        actual, guarded = _panel(natives, raw)
        result["nonempty"] += int(proposal is not None)
        result["proposal_mismatches"] += int(proposal != guarded)
        for m, fit, a, b in zip(models, natives, expected, actual, strict=True):
            row = stats[fit.seed]
            row["vote_mismatches"] += int(a != b)
            if (len(raw) > 600 or not raw.isascii() or not 1 <= len(words) <= WIDTH
                    or sum(reader.number(w) is not None for w in words) < 2):
                row["skipped"] += 1
                continue
            ids = reader.inputs([words], m.vocab, m.blind)[0].tolist()
            delta, gate, tags = _compare(fit, ids)
            row["eligible"] += 1
            row["max_abs"] = max(row["max_abs"], delta)
            row["raw_gate_mismatches"] += gate
            row["raw_tag_mismatches"] += tags
    for fit, (calls, retries) in zip(natives, before, strict=True):
        row = stats[fit.seed]
        row["retries"] = fit.fallbacks - retries
        if (fit.calls - calls != row["eligible"] or row["eligible"] <= row["retries"]
                or row["vote_mismatches"] or result["proposal_mismatches"]):
            raise ValueError("Changed inventory decisions or unverifiable native coverage")
    return dict(**result, seeds=stats)


def paired(models, natives, texts, phase):
    elapsed = {"torch": [], "rust": []}
    start_calls = sum(m.calls for m in natives)
    start_retries = sum(m.fallbacks for m in natives)
    for i, raw in enumerate(texts):
        outputs = []
        order = (("torch", models), ("rust", natives))
        for name, panel in order[::(-1 if (phase+i) % 2 else 1)]:
            start = perf_counter_ns()
            answer = _panel(panel, raw)
            elapsed[name].append(perf_counter_ns()-start)
            outputs.append(answer)
        if outputs[0] != outputs[1]:
            raise ValueError("Changed timed votes or proposal")
    result = dict(questions=len(texts), calls=sum(m.calls for m in natives)-start_calls,
                  retries=sum(m.fallbacks for m in natives)-start_retries)
    for name, times in elapsed.items():
        result[name] = dict(median_us=median(times)/1000,
                            p95_us=sorted(times)[(95*len(times)-1)//100]/1000)
    return result


def controls_check(library, model):
    """Exercise the full ID range and force retries on an isolated fit."""
    from random import Random

    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(8823)
        wide = reader.Reader({str(i): i+3 for i in range(512)}, False, 8823).eval()
        with torch.no_grad():
            wide.embedding.weight[0].fill_(.375)
    synthetic = qualify(wide, library)
    rng = Random(8823)
    drift = 0.
    for n in range(1, WIDTH+1):
        ids = [ROWS-1] + [rng.randrange(1, ROWS) for _ in range(n-1)]
        delta, _, _ = _compare(synthetic, ids+[0]*(WIDTH-n))
        drift = max(drift, delta)

    fit = qualify(model, library)
    prompt = "I have 2 apples and 3 nuts. How many fruits?"
    expected = model.predict(prompt)
    if expected is None or fit.predict(prompt) != expected or fit.fallbacks:
        raise ValueError("No successful proposal before forced retries")
    original = bytes(fit.weights)
    for margin in (0., TOLERANCE, None):
        fit.weights = Weights.from_buffer_copy(original)
        if margin is None:
            fit.weights.body[-1] = float("nan")
        else:
            # Gate matrix and bias are the 50 floats just before the tag projection.
            fit.weights.body[-150:-100] = [0.]*49+[margin]
        before = fit.fallbacks
        if fit.predict(prompt) != expected or fit.fallbacks != before+1:
            raise ValueError("Missing or changed Torch retry")
    return dict(lengths=WIDTH, max_abs=drift, rows=ROWS, forced_retries=fit.fallbacks)


def measure(library):
    from inventory_blind import CASES
    import public_chat

    prior = json.loads((reader.DIRECTORY.parent/"inventory_trial.json").read_bytes())
    public = [raw for raw, _ in public_chat.cases("object_counting")]
    controls = [raw for _, raw, _ in CASES]
    source = public_chat.PINS["object_counting"][2]
    other = sha256(json.dumps(CASES).encode()).hexdigest()
    if (len(public) != 250 or len(controls) != 28 or prior["source"] != source
            or prior["fresh_sha256"] != other):
        raise ValueError("Changed opened inventory sets")
    models, weights = [], {}
    for seed in reader.SEEDS:
        key = f"words-{seed}"
        path = reader.DIRECTORY/(key+".pt")
        weights[key] = sha256(path.read_bytes()).hexdigest()
        if prior["weights"][key]["sha256"] != weights[key]:
            raise ValueError("Changed inventory checkpoint")
        models.append(reader.load(path, seed, False))
    start = perf_counter_ns()
    natives = [qualify(model, library) for model in models]
    setup = (perf_counter_ns()-start)/1e6
    opened = parity(models, natives, public)
    old = parity(models, natives, controls)
    if not opened["nonempty"] + old["nonempty"]:
        raise ValueError("Abstention alone matches every proposal")
    rounds = [paired(models, natives, public+controls, i) for i in range(3)]
    for key in ("eligible", "retries"):
        total = sum(row[key] for group in (opened, old) for row in group["seeds"].values())
        if any(r["calls" if key == "eligible" else key] != total for r in rounds):
            raise ValueError("Changed timed coverage or retry count")
    return dict(torch=str(torch.__version__), threads=torch.get_num_threads(), weights=weights,
                library_sha256=sha256(library.read_bytes()).hexdigest(), tolerance=TOLERANCE,
                qualification_ms=setup, qualification_max_abs={m.seed: m.qualification_error for m in natives},
                probes=PROBES, public_sha256=source, controls_sha256=other,
                public=opened, controls=old, warm_rounds=rounds, synthetic=controls_check(library, models[0]))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("--out", type=Path)
    opts = parser.parse_args()
    torch.set_num_threads(1)
    output = json.dumps(measure(opts.library), sort_keys=True, indent=2, allow_nan=False)
    if opts.out:
        with opts.out.open("x", encoding="utf8", newline="\n") as f:
            f.write(output+"\n")
    else:
        print(output)
