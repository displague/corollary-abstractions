"""Opt-in batch-one specialization of the three linked readers. See ROLE-KERNEL.md."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __package__:
    from . import role_features as features
else:
    import role_features as features


arithmetic, roles = features.arithmetic, features.roles


def _original(models, tensors):
    return torch.cat([m(*tensors) for m in models])


def _masks(before, count):
    """The parser numbers mentions left to right. Padded slots never compete."""
    slot = torch.arange(roles.SLOTS) < count
    forward = before & slot[:, None] & slot[None, :]
    distinct = forward | forward.transpose(1, 2)
    legal = torch.stack((forward, distinct, forward, distinct), 1)
    return ~legal, ~distinct.unsqueeze(-1)


def _one(model, order, ids, rows, start, indices, edges, illegal, excluded):
    # One unpadded sequence in eval mode. ReLU makes the masked-out zeros
    # immaterial to max pooling, except for a completely absent preamble.
    x = torch.cat((model.embedding(ids), rows), -1)
    h = model.local(x.transpose(1, 2)).relu()
    h = (h + model.context(h)).relu()
    query = h[:, :, start:].amax(-1)
    body = h[:, :, :start].amax(-1) if start else torch.zeros_like(query)
    pooled = torch.cat((body, query), -1)
    points = h.gather(2, indices).transpose(1, 2)
    linked = edges.bmm(h.transpose(1, 2))
    context = model.anchor(torch.cat((points, linked), -1)).relu()
    state = (model.request(pooled)[:, None, None] + model.left(context)[:, :, None]
             + model.right(context)[:, None, :] + order)
    scores = model.head(state.relu()).permute(0, 3, 1, 2)
    programs = scores.masked_fill(illegal, -torch.inf).flatten(1)
    alternatives = state.masked_fill(excluded, -torch.inf)
    missing = model.missing(alternatives.amax(dim=(1, 2)).relu())
    return torch.cat((programs, missing), -1)


class _Kernel(arithmetic._Panel):
    def __init__(self, encoder):
        super().__init__(encoder.mode, encoder.models, encoder.quorum)
        self.encoder = encoder
        if (torch.is_autocast_enabled("cpu")
                or any(p.requires_grad or p.dtype != torch.float32 or p.device.type != "cpu"
                       for m in self.models for p in m.parameters())
                or any(m.drop.training or 0 in m.vocab.values() for m in self.models)):
            raise ValueError("Expected frozen float32 CPU readers with zero reserved for padding")
        slot = torch.arange(roles.SLOTS)
        before = (slot[:, None] < slot[None, :]).unsqueeze(0)
        self.masks = {k: _masks(before, k) for k in range(2, roles.SLOTS+1)}
        # Valid pairs have the same ordering at every arity. The two masks
        # remove all padding from both the program and missing heads.
        self.orders = tuple(m.order(before.unsqueeze(-1).float()) for m in self.models)

    def _scores(self, sample, tensors):
        if torch.is_autocast_enabled("cpu"):
            raise ValueError("Autocast changes the frozen order projection")
        text, start = sample
        n = len(text.words)
        ids, rows, pos, edges = tensors
        indices = pos.clamp_min(0)[:, None, :].expand(-1, 32, -1)
        args = (ids[:, :n], rows[:, :n], start, indices, edges[:, :, :n],
                *self.masks[len(text.values)])
        return torch.cat([_one(m, order, *args)
                          for m, order in zip(self.models, self.orders, strict=True)])

    @torch.inference_mode()
    def _decide(self, sample):
        scores = self._scores(sample, self.encoder.tensors(sample))
        return arithmetic._vote(scores, sample[0].values, signed=self.mode == "signed", quorum=self.quorum)


@torch.inference_mode()
def specialize(panel, library=None):
    """Copy the linked panel, qualify its encoder and check all nine mask sizes."""
    encoder = (features.share(panel, explicit=True) if library is None
               else features.qualify(panel, library))
    kernel = _Kernel(encoder)
    for k in kernel.masks:
        raw = " ".join(map(str, range(k))) + (". xe xe?" if k % 2 else "")
        sample = roles.base.prepare(raw)
        tensors = features._typed(sample, kernel.models[0].vocab)
        features._check((kernel._scores(sample, tensors),), (_original(kernel.models, tensors),))
    return kernel


def _inputs():
    import event_capture
    import event_followup
    import public_chat

    groups = {"SVAMP": [q for q, _ in public_chat.cases("SVAMP")]}
    pins = {"SVAMP": public_chat.PINS["SVAMP"][2]}
    for name, source in (("first", event_capture), ("second", event_followup)):
        pairs = source.pairs()
        groups[name+"_opening"] = [a for a, _ in pairs]
        groups[name+"_question"] = [b for _, b in pairs]
        groups[name+"_joined"] = [a+" "+b for a, b in pairs]
        pins[name] = source.INPUT
    return groups, pins


def _digest(digest, result):
    digest.update(json.dumps(vars(result) if result else None, sort_keys=True).encode()+b"\n")


def _audit(groups, original, library):
    """Exercise both public APIs. A missing argument and a failed vote differ."""
    from dataclasses import replace

    audit = {}
    for mode in ("words", "signed"):
        for quorum in (False, True):
            reference = replace(original, mode=mode, quorum=quorum)
            candidates = (specialize(reference), specialize(reference, library))
            records = {}
            for name, texts in groups.items():
                digest = sha256()
                eligible = proposals = missing = negative = 0
                for raw in texts:
                    expected = reference(raw)
                    decision = reference.infer(raw)
                    for panel in candidates:
                        if panel(raw) != expected or panel.infer(raw) != decision:
                            raise ValueError("Changed role proposal or ordered decision")
                    _digest(digest, expected)
                    eligible += roles.base.prepare(raw) is not None
                    missing += decision[0] == "missing"
                    proposals += expected is not None
                    negative += expected is not None and expected.value < 0
                records[name] = dict(texts=len(texts), eligible=eligible, proposals=proposals,
                                     negative=negative, missing=missing, refused=eligible-proposals-missing,
                                     proposals_sha256=digest.hexdigest())
            count = 2*sum(row["eligible"] for row in records.values())
            if any(p.encoder.calls != count or p.encoder.fallbacks for p in candidates):
                raise ValueError("Unexpected audit encoder calls or retries")
            audit[mode+("_quorum" if quorum else "")] = records
    return audit


def _plan_indices(values):
    """Time just the executable choice construction in the nonnegative vote."""
    choices = {}
    for index, plan in arithmetic._programs(len(values)):
        result = plan.execute(values, arithmetic.Python)
        if result is not None and result >= 0:
            choices[index] = result, plan
    return [*choices, roles.MISSING]


def _round(groups, panels, audit, phase, *, original=None):
    names = tuple(panels)
    encoders = {k: p.encoder if isinstance(p, _Kernel) else p for k, p in panels.items()}
    counts = {k: e.calls for k, e in encoders.items()}
    timings = {stage: {k: [] for k in names} for stage in ("whole", "encoding", "forwards", "vote")}
    plans = {"all": []}
    checks = {}
    for name, texts in groups.items():
        one_changed = eligible = 0
        digest = sha256()
        for raw in texts:
            i = phase % len(names)
            phase += 1
            order = names[i:]+names[:i]
            results = {}
            for key in order:
                start = perf_counter_ns()
                proposal = panels[key](raw)
                timings["whole"][key].append(perf_counter_ns()-start)
                results[key] = proposal
            if any(value != results["typed"] for value in results.values()):
                raise ValueError("Changed timed proposal")
            _digest(digest, results["typed"])
            sample = roles.base.prepare(raw)
            if sample is None:
                continue
            eligible += 1
            values = sample[0].values
            encodings, scores, votes = {}, {}, {}
            for key in order:
                panel, encoder = panels[key], encoders[key]
                start = perf_counter_ns()
                x = encoder.tensors(sample)
                encoded = perf_counter_ns()
                score = (panel._scores(sample, x) if isinstance(panel, _Kernel)
                         else _original(panel.models, x))
                scored = perf_counter_ns()
                vote = arithmetic._vote(score, values, signed=False)
                end = perf_counter_ns()
                timings["encoding"][key].append(encoded-start)
                timings["forwards"][key].append(scored-encoded)
                timings["vote"][key].append(end-scored)
                encodings[key], scores[key], votes[key] = x, score, vote
            if original is not None:
                tensors = [roles.tensors([sample], m.vocab, m.arm) for m in original.models]
                for x in tensors:
                    features._check(x, encodings["typed"])
                baseline = torch.cat([m(*x) for m, x in zip(original.models, tensors, strict=True)])
                features._check((baseline,), (scores["typed"],))
            for key in names:
                features._check(encodings[key], encodings["typed"])
                features._check((scores[key],), (scores["typed"],))
                if votes[key] != votes["typed"]:
                    raise ValueError("Changed executable vote")
            single = arithmetic._vote(scores["typed"][:1], values, signed=False)
            one_changed += single != votes["typed"]
            start = perf_counter_ns()
            _plan_indices(values)
            elapsed = perf_counter_ns()-start
            plans["all"].append(elapsed)
            plans.setdefault(str(len(values)), []).append(elapsed)
        reference = audit["words"][name]
        if eligible != reference["eligible"] or digest.hexdigest() != reference["proposals_sha256"]:
            raise ValueError("Changed ordered arithmetic replay")
        checks[name] = dict(eligible=eligible, first_fit_disagreements=one_changed)
    total = 2*sum(row["eligible"] for row in checks.values())
    if any(e.calls-counts[k] != total or e.fallbacks for k, e in encoders.items()):
        raise ValueError("Unexpected timed encoder calls or retries")
    report = {k: features._timing(samples) for k, samples in timings.items()}
    report["plans_only"] = features._timing(plans)
    return checks, report


@torch.inference_mode()
def measure(library):
    groups, pins = _inputs()
    start = perf_counter_ns()
    original = arithmetic.build("words")
    setup = {"original": (perf_counter_ns()-start)/1e6}
    panels = {}
    for key, build in (("typed", lambda: features.share(original, explicit=True)),
                       ("native", lambda: features.qualify(original, library)),
                       ("typed_kernel", lambda: specialize(original)),
                       ("native_kernel", lambda: specialize(original, library))):
        start = perf_counter_ns()
        panels[key] = build()
        setup[key] = (perf_counter_ns()-start)/1e6
    audit = _audit(groups, original, library)
    checks, _ = _round(groups, panels, audit, 0, original=original)
    if not checks["SVAMP"]["first_fit_disagreements"] or not audit["words"]["SVAMP"]["proposals"]:
        raise ValueError("Vacuous controls")
    rounds = []
    for phase in range(1, 4):
        evidence, timing = _round(groups, panels, audit, phase)
        if evidence != checks:
            raise ValueError("Changed role checks across rounds")
        rounds.append(timing)
    return dict(manifest=arithmetic.sources.PINS["third"][0], seeds=roles.SEEDS,
                torch=str(torch.__version__), python=sys.version.split()[0], threads=torch.get_num_threads(),
                library_sha256=sha256(library.read_bytes()).hexdigest(), inputs=pins,
                setup_ms=setup, audit=audit, checks=checks, mismatches=0, retries=0, warm_rounds=rounds)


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
