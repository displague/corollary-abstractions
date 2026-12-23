"""Opened controls. Keep interventions and gold-permission bounds out of Chat."""
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_history as prior
from event_history import chat, evaluate, old, plain, second, trial
from event_replay import grade, loss, statuses


def writers():
    for name, module, stem in (("one", trial, "event"), ("two", second, "event_second")):
        pairs = module.pairs()
        keys = old.pinned(stem+"_keys.json", evaluate.KEY if module is trial else second.KEY)
        yield name, pairs, evaluate.validate(pairs, keys)


def measure(arms, pairs, expected):
    reader = chat.factory(arms["both"])
    cases = [prior.change(reader, lines, True) for lines in pairs]
    other = chat.factory(arms["frozen"])
    retained = [prior.change(other, lines, True) for lines in pairs]
    if any(a["first"] != b["first"] for a, b in zip(cases, retained, strict=True)):
        raise ValueError("Changed openings")
    extract = loss.public_chat.extract
    programs = [reader.candidate.policy.arithmetic(" ".join(lines)) for lines in pairs]
    controls = dict(refuse=[None]*len(pairs),
                    add=[sum(grade.amounts(s)[:2]) for s, _ in pairs],
                    retained=[extract(r["answer"]) for r in retained],
                    checked=[extract(r["answer"]) for r in cases],
                    direct=[p.value if p else None for p in programs])
    controls["permission"] = [v if y["value"] is not None else None
                              for v, y in zip(controls["direct"], expected, strict=True)]
    before = [prior.change(reader, lines, False) for lines in pairs]
    controls["pending"] = [extract(r["answer"]) for r in before]
    ordinary = chat.factory()
    controls["ordinary"] = [extract(trial.capture.session(ordinary, lines)["replies"][-1])
                            for lines in pairs]
    paths = []
    for case, y, p in zip(cases, expected, programs, strict=True):
        link = case["link"]
        path = dict(first=extract(case["first"]), pending=case["pending"],
                    linked=link["decision"] if link else None, visible=extract(case["answer"]),
                    emitted=bool(case["trace"]), supported=y["value"] is not None,
                    op=p.op if p else None, slots=p.slots if p else None)
        paths.append(path)
    return dict(paths=paths, results={k: statuses(v, expected) for k, v in controls.items()})


def run():
    arms, _ = chat.methods(chat.typed.expression_engine.BINARY)
    arms.update(chat.comparisons(arms))
    return {k: measure(arms, pairs, expected) for k, pairs, expected in writers()}


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, default=str))
