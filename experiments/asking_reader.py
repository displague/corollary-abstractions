"""Use the qualified Rust inquiry panel for a current-turn intent vote."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
from time import perf_counter_ns

import asking_chat as chat
import asking_fit as fit
import inquiry_native as native
import expression_engine
from binding_reader import ROOT


PIN = "57b272eadabb915d21c7c1108f04f6cf6167d440ac4c777a2171ca76f775aecc"
SINGLES = tuple(f"ordered-{seed}" for seed in fit.SEEDS)


def load(folder=ROOT/"asking-fits"):
    text = (ROOT/"asking_fit.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError("Different training receipt")
    report = json.loads(text)
    roster = {f"{arm}-{seed}" for arm in fit.ARMS for seed in fit.SEEDS}
    if (set(report["weights"]) != roster or folder.is_symlink()
            or {p.name for p in folder.iterdir()} != {k+".pt" for k in roster}):
        raise ValueError("Changed checkpoint roster")
    panels = {}
    for arm in fit.ARMS:
        models = []
        for seed in fit.SEEDS:
            path = folder/f"{arm}-{seed}.pt"
            if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
                raise ValueError("Expected regular file")
            data = path.read_bytes()
            row = report["weights"][path.stem]
            if len(data) != row["bytes"] or sha256(data).hexdigest() != row["sha256"]:
                raise ValueError("Different checkpoint")
            model = fit.reader.load(BytesIO(data), seed, False)
            if (fit.digest(model.vocab) != report["vocabulary"]
                    or sum(p.numel() for p in model.parameters()) != row["parameters"]):
                raise ValueError("Different vocabulary or architecture")
            models.append(model.requires_grad_(False))
        panels[arm] = tuple(models)
    return panels


@dataclass
class Decision:
    arm: str
    vocab: object
    voters: object
    single: int | None = None
    skipped: int = 0
    calls: int = 0

    def __call__(self, raw, previous):
        # Deliberately ignores turn position. Out-of-scope turns keep earlier behavior.
        terms = fit.words(raw)
        if not 1 <= len(terms) <= fit.reader.WIDTH:
            self.skipped += 1
            return True
        self.calls += 1
        bits = self.voters(fit.encode(terms, self.vocab, self.arm))
        if len(bits) != 3 or any(type(v) is not bool for v in bits):
            raise ValueError("Incomplete vote")
        return sum(bits) >= 2 if self.single is None else bits[self.single]


def compose(full):
    start = perf_counter_ns()
    panels = load()
    middle = perf_counter_ns()
    dll = expression_engine.BINARY
    methods = {}
    for arm, models in panels.items():
        read = Decision(arm, models[0].vocab, native.qualify(models, dll))
        methods[arm] = chat.Policy(full, read)
    ordered = methods["ordered"].decide
    methods["typed"] = chat.Policy(full, replace(ordered, voters=native.typed(panels["ordered"])))
    for i, name in enumerate(SINGLES):
        methods[name] = chat.Policy(full, replace(ordered, single=i))
    return methods, dict(load_ms=(middle-start)/1e6, qualify_ms=(perf_counter_ns()-middle)/1e6)
