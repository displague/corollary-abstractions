"""Question-blind controls under the unchanged evidence policy."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_boundary as prior
from inquiry_boundary import chat, score, reader, bounds, plain
from paired_arithmetic import Proposal


@dataclass(frozen=True)
class Control:
    name: str
    source: str
    arithmetic: object

    def __call__(self, _):
        if self.name == "source":
            return self.arithmetic(self.source)
        if self.name == "add":
            values = prior.parse(self.source).values
            return Proposal(sum(values), "add", (0, 1), "Constant operation")
        raise ValueError("Unknown control")


class Attempt(chat.Attempt):
    def __init__(self, policy, name):
        super().__init__(policy)
        self.name = name

    def resolve(self, raw, candidates):
        saved = self.policy
        source = chat.choose(candidates, reader.fit.tokens(raw))[1]
        self.policy = replace(saved, arithmetic=Control(self.name, source, saved.arithmetic))
        try:
            return super().resolve(raw, candidates)
        finally:
            self.policy = saved


class Trial(chat.Trial):
    def __init__(self, policy, name):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy, name))


def groups():
    fresh = prior.histories()
    return [*bounds.opened(), ("four", fresh, score.labels(fresh, score.old.pinned("inquiry_keys.json", score.KEY)))]


def run():
    expected = json.loads((chat.study.ROOT/"inquiry_boundary.json").read_bytes())
    models, _ = prior.previous.methods()
    options, _ = reader.compose(models)
    policy = options["ordered"]
    result = {}
    for writer, histories, keys in groups():
        output = {}
        for split in ("inferred", "turn", "source", "add"):
            instance = (prior.Trial(policy, split) if split in prior.SPLITS else Trial(policy, split))
            sessions = [chat.diagnose(instance, history) for history in histories]
            rows = [dict(replies=[r["reply"] for r in steps], traces=[r["trace"] for r in steps])
                    for steps in sessions]
            values = bounds.grade.numbers(rows, bounds.loss.public_chat.extract, -1)[0]
            marks = bounds.grade.marks(values, keys)
            digest = bounds.ROLE._digest(sessions)
            if split in prior.SPLITS and expected["writers"]["ordered"][writer][split]["digest"] != digest:
                raise ValueError("Changed opening controls")
            output[split] = dict(**marks, digest=digest, proof=bounds.evidence(rows, histories, keys))
        result[writer] = output
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
