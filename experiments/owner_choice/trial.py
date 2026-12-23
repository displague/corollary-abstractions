"""Offline prefix replay. Run from the repository root with -m. See PROTOCOL.md."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

from . import audit, reference
from .episodes import cases
from .language import Prediction, read
from .records import History, digest, record


HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
READERS = [f"{arm}-{n}" for arm in ("words", "shape") for n in (11, 23, 47)]
NAMES = ("reference", "nearest", *READERS)


def check(name):
    """Check exact file bytes for artifacts and LF text for portable sources."""
    pins = json.loads((HERE / "pins.json").read_bytes())
    for rel, expected in pins["sources"].items():
        text = (HERE.parent / rel).read_text(encoding="utf-8")
        if sha256(text.encode()).hexdigest() != expected:
            raise ValueError(f"Changed input {rel}")
    if name == "reference":
        if (reference.long_reference.files() != pins["reference"]
                or sha256(reference.INSTRUCTION.encode()).hexdigest() != pins["instruction"]):
            raise ValueError("Changed local reference")
    else:
        fit = json.loads((RESULTS / "choice_training.json").read_bytes())
        if set(fit["checkpoints"]) != {r+".pt" for r in READERS}:
            raise ValueError("Changed seed panel")
        for filename, expected in fit["checkpoints"].items():
            path = RESULTS / "choice-readers" / filename
            if sha256(path.read_bytes()).hexdigest() != expected["sha256"]:
                raise ValueError(f"Changed checkpoint {filename}")
        for filename, expected in fit["sources_sha256"].items():
            path = HERE / filename if filename == "learn.py" else HERE.parent / filename
            source = path.read_text(encoding="utf-8")
            if filename == "train_owners.py":
                source = source.replace("\n", "\r\n")
            if sha256(source.encode()).hexdigest() != expected:
                raise ValueError(f"Changed training source {filename}")
    return digest(pins)


def load(name, native=False):
    if name == "reference":
        run, meta = reference.load()

        def model(lines, question, pending):
            raw, cut = run(lines, question, pending)
            return Prediction(reference.decode(raw, cut), (raw, cut))
        return model, meta, None

    import torch
    from . import learn
    torch.set_num_threads(1)
    backend = learn
    if native:
        if not (HERE / "native.py").is_file():
            raise RuntimeError("Use the separately frozen native checkout")
        from . import native as backend
    started = perf_counter_ns()
    if name == "nearest":
        from .language import nearest
        model = nearest(learn.load("words", 11).vocab)
    else:
        arm, seed = name.split("-")
        model = backend.load(arm, int(seed))

    def infer(lines, current, pending):
        return read(lambda line: backend.predict(model, line), lines, current, pending)

    meta = dict(torch=str(torch.__version__), python=sys.version.split()[0], threads=1,
                backend=backend.__name__, load_s=round((perf_counter_ns()-started)/1e9, 6))
    if native:
        approval = json.loads(backend.receipt())
        meta.update(binary=approval["binary"], sources=approval["sources"])
    return infer, meta, model


def turns(c, infer, is_reference):
    """Schedule children only from an actual ask. Never pass the scene to inference."""
    invalid = c.variant == "invalid"
    pending = (c.question, "ASK") if invalid else None
    original = c.invalid if invalid else c.question

    def request(current, before):
        start = perf_counter_ns()
        prediction = infer(c.lines, current, before)
        return prediction, perf_counter_ns()-start

    parent, elapsed = request(original, pending)
    yield ("invalid" if invalid else "-"), original, parent, elapsed
    if c.variant == "regular" and c.state == 1:
        for k, reply in enumerate(c.replies):
            if parent.action == "ask":
                utterance = parent.raw[0] if is_reference else "ASK"
                child, elapsed = request(reply, (c.question, utterance))
                yield str(k), reply, child, elapsed
            else:
                yield str(k), reply, None, None


def score(schedule, trusted, infer, is_reference):
    """Check proof and common action independently. Keep every error and abstention."""
    rows, raw, seen = [], [], set()
    for c in schedule:
        parent_passed = False
        start = History(c.lines)
        if c.variant == "invalid":
            start = replace(start, pending=(c.question, c.follow))
        for branch, query, pred, duration in turns(c, infer, is_reference):
            child = branch in ("0", "1")
            idx = (c.episode, c.revision, 1 if branch == "-" else 2, branch)
            if idx in seen:
                raise ValueError("Duplicate request")
            seen.add(idx)
            gold = trusted[idx]
            action = gold["value"] if gold["decision"] == "answer" else gold["decision"]
            value = pred.action if pred else None
            status = ("blocked" if pred is None else "abstained" if value is None
                      else "correct" if type(value) is type(action) and value == action else "wrong")
            reason = None
            if not is_reference:
                if child and not parent_passed:
                    reason = "parent"
                elif pred is None or pred.decision is None:
                    reason = "abstained"
                else:
                    result, after = record(c, replace(start), query, pred.decision, branch)
                    reason = audit.mismatch(result, gold)
                    if branch == "-" and not reason and value == "ask":
                        parent_passed = True
                        start = after
                    if not reason and status != "correct":
                        raise ValueError("Valid proof but incorrect action")
            role = ("probe" if gold["decision"] == "refuse" else "reply" if child else
                    "explicit" if c.explicit_owner else "initial")
            rows.append(dict(idx=idx, scene=c.s, block=c.b, state=c.state, q=c.q, p=c.p,
                             owner=c.explicit_owner, role=role, target=action, value=value,
                             status=status, mismatch=reason, ns=duration))
            raw.append([idx, pred.raw if pred else None])
    if seen != trusted.keys() or len(rows) != 930:
        raise ValueError("Incomplete coverage")
    return rows, digest(raw)


def run(name, native=False):
    from .report import summarize
    if native and name not in READERS:
        raise ValueError("Only fitted readers support native comparison")
    fingerprint = check(name)
    typed = json.loads((RESULTS / "owner_typed.json").read_bytes())
    for population in audit.PINS:
        if audit.check(population) != typed[population]:
            raise ValueError("Changed structured comparison")
    started = perf_counter_ns()
    infer, meta, model = load(name, native)
    result = dict(name=name, pins=fingerprint, setup_ms=round((perf_counter_ns()-started)/1e6, 3),
                  meta=meta, populations={})
    for population in audit.PINS:
        bound = typed[population]["controls"]["original"]["all"]["blind_decision_pairs_upper_bound"]
        rows, trace = score(cases(population), audit.expected(population), infer, name == "reference")
        result["populations"][population] = summarize(rows, trace, bound, name == "reference")
    import torch
    if name == "reference" and torch.cuda.is_available():
        meta["peak_tensor_bytes"] = torch.cuda.max_memory_allocated()
    if native:
        meta.update(calls=model.calls, fallbacks=model.fallbacks)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=NAMES)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    with (patch("socket.socket.connect", side_effect=RuntimeError("offline test")) as connect,
          patch("socket.socket.connect_ex", side_effect=RuntimeError("offline test")) as connect_ex):
        report = run(args.name, args.native)
        connect.assert_not_called()
        connect_ex.assert_not_called()
        print(json.dumps(report, sort_keys=True, indent=2))
