"""Offline arithmetic experiment. See PAIRED-ARITHMETIC.md for the frozen comparison."""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

# These frozen experiments also support running as scripts from this directory.
with patch.object(sys, "path", [str(Path(__file__).resolve().parent), *sys.path]):
    from operation_program import Op, Program, Python
    import role_reader as roles
    import role_sources_trial as sources


MODES = ("words", "masked", "difference", "signed")


@dataclass(frozen=True)
class Proposal:
    value: int
    op: str
    slots: tuple[int, int]
    basis: str


@lru_cache(maxsize=9)
def _programs(n):
    """Enumerate the frozen reader's legal classes by arity, never by question."""
    return tuple(((int(op)*roles.SLOTS+i)*roles.SLOTS+j, Program(op, i, j))
                 for op in Op for i in range(n) for j in range(n)
                 if i != j and (i < j or op in (Op.SUBTRACT, Op.DIVIDE)))


def _vote(scores, values, *, signed, quorum=False):
    choices = {}
    for index, plan in _programs(len(values)):
        result = plan.execute(values, Python)
        if result is not None and (signed or result >= 0):
            choices[index] = result, plan
    indices = [*choices, roles.MISSING]
    logits = scores[:, indices]
    if not logits.isfinite().all():
        return None, None
    means = logits.softmax(dim=1).mean(dim=0)
    best, = torch.where(means == means.max())
    if best.numel() != 1:
        return None, None
    if quorum and means[best.item()].item() < 0.5:
        return None, None
    winner = indices[best.item()]
    if winner == roles.MISSING:
        return "missing", None
    return choices[winner]


@dataclass(frozen=True)
class _Panel:
    mode: str
    models: tuple
    quorum: bool = False

    @torch.inference_mode()
    def _decide(self, sample):
        values = sample[0].values
        if self.mode == "difference":
            i, j = (0, 1) if values[0] >= values[1] else (1, 0)
            plan = Program(Op.SUBTRACT, i, j)
            return plan.execute(values, Python), plan
        scores = torch.cat([m(*roles.tensors([sample], m.vocab, m.arm)) for m in self.models])
        return _vote(scores, values, signed=self.mode == "signed", quorum=self.quorum)

    def infer(self, raw):
        """Scorer API. Keep explicit MISSING separate from parse and vote failures."""
        sample = roles.base.prepare(raw)
        if sample is None:
            return None, None
        value, plan = self._decide(sample)
        if plan is None:
            return value, None
        return value, (int(plan.op), plan.left, plan.right)

    def __call__(self, raw):
        """Chat API. Only an executed, unambiguous program can supply a reply."""
        sample = roles.base.prepare(raw)
        if sample is None:
            return None
        value, plan = self._decide(sample)
        if plan is None:
            return None
        values = sample[0].values
        i, j = plan.left, plan.right
        condition = ("I assumed a nonnegative count. " if self.mode in ("words", "masked")
                     else "I took the absolute difference. " if self.mode == "difference" else "")
        basis = (f"{condition}Using amounts {i+1} and {j+1} in mention order, "
                 f"{values[i]} {'+-*/'[plan.op]} {values[j]} = {value}. "
                 "I may have read the question incorrectly.")
        return Proposal(value, plan.op.name.lower(), (i, j), basis)


def build(mode, *, quorum=False):
    """Verify the pinned roster once. No training data or evaluation inputs required."""
    if mode not in MODES:
        raise ValueError("Unknown arithmetic comparison")
    if mode == "difference":
        return _Panel(mode, ())
    records = sources.records("third")
    arm = "context" if mode == "masked" else "linked"
    models = []
    for seed in roles.SEEDS:
        key = f"{arm}-{seed}"
        path, row = records[key]
        models.append(roles.load(path.read_bytes(), key, row))
    return _Panel(mode, tuple(models), quorum)


def regression():
    """Run archived independent writers only. Return aggregates, never individual replies."""
    from role_score import fresh
    results = {}
    for mode in MODES:
        panel = build(mode)
        results[mode] = {}
        for name, kwargs in (("first", {}), ("second", {"second": True}), ("third", {"third": True})):
            report = fresh(panel.infer, **kwargs)
            results[mode][name] = dict(
                right=report["right"], wrong=report["wrong"], unscored=report["unscored"],
                correct_numbers=report["numeric"]["right"], wrong_numbers=report["wrong_numbers"],
                exact_programs=report["numeric"]["exact"], pairs=report["pairs"],
                reversals=report["groups"]["direction"]["pairs"], missing=report["missing"],
                controls=report["controls"], timing=report["timing"],
                choices_sha256=report["choices_sha256"])
    return dict(manifest=sources.PINS["third"][0], seeds=roles.SEEDS, results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")), \
         patch("socket.socket.connect_ex", side_effect=AssertionError("network")):
        print(json.dumps(regression(), indent=2, sort_keys=True))
