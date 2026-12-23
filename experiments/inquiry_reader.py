"""Load only the frozen permission heads and compose them at the existing fallback."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from time import perf_counter_ns

import inquiry_chat as chat
import inquiry_fit as fit
import inquiry_native as native


ROOT = chat.study.ROOT
PIN = "8859114bfce3b4e2e655012642bca8273eb9428b4f2afdb8cdde9be747a5cff9"
SINGLES = tuple(f"ordered-{seed}" for seed in fit.SEEDS)


def load(directory=ROOT/"inquiry-controlled"):
    text = (ROOT/"inquiry_fit.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError("Changed training receipt")
    receipt = json.loads(text)
    rows = receipt["weights"]
    roster = {f"{arm}-{i}" for arm in fit.ARMS for i in fit.SEEDS}
    if (set(rows) != roster or directory.is_symlink()
            or {p.name for p in directory.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Wrong gate roster")
    result = {}
    for arm in fit.ARMS:
        models = []
        for i in fit.SEEDS:
            key = f"{arm}-{i}"
            path = directory/(key+".pt")
            if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
                raise ValueError("Expected one regular file")
            data = path.read_bytes()
            if len(data) != rows[key]["bytes"] or sha256(data).hexdigest() != rows[key]["sha256"]:
                raise ValueError("Wrong gate weights")
            model = fit.reader.load(BytesIO(data), i, False)
            if sum(p.numel() for p in model.parameters()) != rows[key]["parameters"]:
                raise ValueError("Unexpected parameter count")
            models.append(model.requires_grad_(False))
        result[arm] = tuple(models)
    return frozenset(receipt["common"]), result


@dataclass(frozen=True)
class Gate:
    arm: str
    common: frozenset
    vote: object
    single: int | None = None

    def votes(self, source, question):
        if len(source)+len(question)+1 > fit.reader.WIDTH:
            return None
        words, _ = fit.prepared(source, question, self.common, self.arm)
        votes = self.vote(words)
        if len(votes) != 3 or not all(type(v) is bool for v in votes):
            raise ValueError("Incomplete eligibility panel")
        return votes

    def __call__(self, source, question):
        votes = self.votes(source, question)
        if votes is None:
            return False
        return sum(votes) >= 2 if self.single is None else votes[self.single]


def compose(models):
    start = perf_counter_ns()
    common, panels = load()
    split = perf_counter_ns()
    dll = chat.study.chat.typed.expression_engine.BINARY
    result = chat.controls(models)
    for arm, panel in panels.items():
        vote = native.qualify(panel, dll)
        result[arm] = chat.Policy(arm, models["overlap"], Gate(arm, common, vote))
    ordered = result["ordered"]
    for i, name in enumerate(SINGLES):
        result[name] = replace(ordered, name=name, permit=replace(ordered.permit, single=i))
    result["typed"] = replace(ordered, name="typed", permit=Gate("ordered", common, native.typed(panels["ordered"])))
    result["guarded"] = replace(ordered, name="guarded", reject_new=True, hide_echo=True)
    result["novel"] = replace(ordered, name="novel", reject_new=True)
    result["echo"] = replace(ordered, name="echo", hide_echo=True)
    result["earlier_linked"] = models["linked"]
    result["frozen"] = models["frozen"]
    result["sum"] = models["sum"]
    return result, dict(load_ms=(split-start)/1e6, qualify_ms=(perf_counter_ns()-split)/1e6)
