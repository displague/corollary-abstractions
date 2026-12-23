"""Opened two-through-ten memory study with the frozen Words arithmetic panel."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from turn_reader import chat, fit, trial, ROOT
import turn_bounds
import turn_public as public
import turn_replay as replay
import question_families as equations
from quantity_literals import SLOTS, parse
from requested_program import prepare


def candidates(history, raw, limit):
    query = fit.base.tokens(raw)
    if not query:
        return
    for distance, message in enumerate(reversed(history), 1):
        words = fit.base.tokens(message)
        if not words or len(words+query) > fit.base.WIDTH:
            continue
        data = parse(message)
        if (data and 2 <= len(data.values) <= limit
                and len(data.values) == sum(w.isdigit() for w in words)):
            yield distance, message, words, data.values


def program(panel, source, query, split):
    if split == "add":
        return fit.base.PROGRAMS[0]
    body = parse(source)
    sample = prepare(source+" "+query)
    if not body or not sample:
        return None
    text, start = sample
    n = len(body.values)
    if text.values[:n] != body.values or text.words[:len(body.words)] != body.words:
        raise ValueError("Changed addresses")
    if split != "inferred":
        start = len(body.words)
    if start >= len(text.words):
        return None
    _, plan = panel._decide((text, start))
    if plan is not None and max(plan.left, plan.right) < n:
        return plan
    return None


class Attempt(chat.Attempt):
    def __init__(self, policy, split):
        super().__init__(policy)
        self.split = split

    def memory_plan(self, source, raw, words, query, values):
        return program(self.policy.arithmetic, source, raw, self.split)

    def reply(self, raw):
        options = list(candidates(self.history, raw, 2 if self.split == "narrow" else SLOTS))
        if not options:
            return super().reply(raw)
        query = fit.base.tokens(raw)
        distance, source, words, values = chat.choose(options, query)
        allowed = self.condition.permit(words, query)
        step = self.decision = dict(distance=distance, allowed=allowed, stage="rejected")
        if allowed:
            plan = self.memory_plan(source, raw, words, query, values)
            step["stage"] = "no program" if plan is None else "program"
            if plan is not None:
                answer = plan.execute(values, self.method.engine)
                if answer is not None and answer >= 0:
                    i, j = plan.left, plan.right
                    self.trace = dict(source=source, distance=distance, prior=True, people=[],
                                      kind="program", op=plan.op.name.lower(), slots=(i, j), total=answer)
                    return str(answer), (f'I used your earlier message “{source}” and assumed you meant '
                                         f'{values[i]} {"+-*/"[plan.op]} {values[j]} = {answer}. '
                                         'I may have misunderstood the connection.')
        self.previous = None
        return chat.study.chat.typed.Attempt.reply(self, raw)


class Trial(chat.Trial):
    def __init__(self, policy, split):
        chat.study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy, split))


def attribution(rows, record, earlier, targets, pairs):
    changes = []
    exact = []
    for i, (row, c, before, meta, pair) in enumerate(zip(
            rows, record["outcomes"], earlier["outcomes"], targets, pairs, strict=True), 1):
        if c != before:
            changes.append((i, c, before))
        trace = row["traces"][-1] or {}
        if "distance" not in trace:
            continue
        step = row["decisions"][-1]
        if (trace["distance"] != 1 or trace.get("prior") is not True or trace["source"] != pair[0]
                or not step or step["distance"] != 1 or step["allowed"] is not True or step["stage"] != "program"
                or trace.get("total") != public.public.extract(row["replies"][-1])):
            raise ValueError("Wrong program provenance")
        if meta.target is None:
            continue
        plan = equations.Program.decode(meta.target)
        if (plan.op.name.lower(), plan.left, plan.right) == (trace["op"], *trace["slots"]):
            if c != "c" or trace["total"] != meta.answer:
                raise ValueError("Invalid keyed program")
            exact.append(i)
    return dict(gained=sum(c == "c" for _, c, _ in changes), lost=sum(o == "c" for _, _, o in changes),
                new_wrong=sum(c == "w" for _, c, _ in changes), exact=len(exact),
                gained_exact=sum(i in exact for i, c, _ in changes if c == "c"))


def run():
    methods, _ = replay.reader.compose()
    pairs, labels, _ = public.schedule()
    targets, _ = equations.public_rows()
    original = json.loads((ROOT/"turn_public.json").read_bytes())["local"]["methods"]["turn"]
    opened = json.loads((ROOT/"turn_replay.json").read_bytes())["opened"]["turn"]
    groups = turn_bounds.groups()
    _, reference = replay.old.ROLE._scripts(replay.script_factory, methods["frozen"], replay.old.loss.whole_chat)
    results = {}
    for split in ("narrow", "turn", "inferred", "add", "open"):
        policy = methods["overlap" if split == "open" else "inferred"]
        def factory(candidate=None):
            return Trial(candidate, split)
        instance = factory(policy)
        instance.reply(trial.loss.whole_chat.QUESTION)
        rows = [trial.session(instance, pair) for pair in pairs]
        grade = public.score(rows, pairs, labels, fallback=trial.grade.FALLBACK)
        evidence = attribution(rows, grade, original, targets, pairs)
        with patch.object(replay.reader, "factory", factory):
            earlier = {k: replay.measure(policy, lines, keys) for k, lines, keys in groups}
            scripts = replay.scripts(policy, reference)
        if split == "narrow" and (grade["answers"] != original["answers"] or earlier != opened
                                  or scripts["changed"]):
            raise ValueError("Narrow replication changed")
        results[split] = dict(public=grade, evidence=evidence, opened=earlier, scripts=scripts)
    return dict(source=public.public.PINS["SVAMP"][2], results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
