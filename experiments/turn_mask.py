"""Post-open legality and missing-vote interventions. Excludes the fifth writer."""
from pathlib import Path
import json
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import turn_public as public
import turn_reader as reader
from turn_reader import chat, fit, native, trial
from turn_replay import measure, turn_bounds


def select(logits, values, engine, mask, bypass):
    present, choice = reader.decision(logits)
    if mask:
        legal = [i for i, op in enumerate(fit.base.PROGRAMS)
                 if (answer := op.execute(values, engine)) is not None and answer >= 0]
        if not legal:
            return False, None
        scores = torch.tensor(logits, dtype=torch.float32)[:, 2:][:, legal].softmax(1).mean(0)
        winners, = torch.where(scores == scores.max())
        choice = legal[winners.item()] if len(winners) == 1 else None
    return present or bypass, choice


class Attempt(reader.Attempt):
    def __init__(self, policy, mask, bypass):
        super().__init__(policy)
        self.mask, self.bypass = mask, bypass

    def resolve(self, raw, candidates):
        policy = self.condition
        query = fit.base.tokens(raw)
        row = chat.choose(candidates, query)
        distance, _, source, values = row
        allowed = policy.permit(source, query)
        step = self.decision = dict(distance=distance, allowed=allowed, stage="rejected")
        if not allowed:
            return None
        features = fit.encode(source, query, policy.vocab, policy.original.forms, policy.arm)
        yes, choice = select(policy.infer(*features), values, policy.original.engine, self.mask, self.bypass)
        step.update(present=yes, choice=choice, stage="no program")
        if not yes or choice is None:
            return None
        step["stage"] = "program"
        return row, fit.base.PROGRAMS[choice]


class Trial(chat.Trial):
    def __init__(self, policy, mask, bypass):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy, mask, bypass))


def compare(original, codes):
    transitions = list(zip(original, codes, strict=True))
    return dict(gained=sum(a != "c" and b == "c" for a, b in transitions),
                lost=sum(a == "c" and b != "c" for a, b in transitions),
                new_wrong=sum(a != "w" and b == "w" for a, b in transitions))


def run():
    from dataclasses import replace
    from unittest.mock import patch

    reference = json.loads((reader.ROOT/"turn_replay.json").read_bytes())["opened"]
    baseline = json.loads((reader.ROOT/"turn_public.json").read_bytes())["local"]["methods"]
    methods, _ = reader.compose()
    _, panels = reader.load()
    pairs, labels, _ = public.schedule()
    groups = turn_bounds.groups()
    results = {}
    for arm in ("full", "hidden", "broken"):
        # A new decision margin after masking needs its own qualification.
        # Keep all interventions including their replication control on CPU Torch.
        policy = replace(methods[arm], infer=native.typed(panels[arm]))
        output = results[arm] = {}
        for name, mask, bypass in (("unchanged", False, False), ("legal", True, False),
                                   ("bypass", False, True), ("both", True, True)):
            instance = Trial(policy, mask, bypass)
            rows = [trial.session(instance, pair) for pair in pairs]
            report = public.score(rows, pairs, labels, fallback=trial.grade.FALLBACK)
            report.pop("timing")
            report.pop("total_ms_per_correct")
            report.update(compare(baseline[arm]["outcomes"], report["outcomes"]))
            with patch.object(reader, "factory", return_value=instance):
                opened = {k: measure(policy, lines, keys) for k, lines, keys in groups}
            if name == "unchanged" and (report["answers"] != baseline[arm]["answers"]
                                        or opened != reference[arm]):
                raise ValueError("Intervention control did not reproduce the transcript")
            output[name] = dict(public=report, opened=opened)
    return dict(fits=reader.PIN, conditions=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
