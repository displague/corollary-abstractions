"""Run all variants before consulting the inventory key. No task ID enters Chat."""
import json
import sys
from pathlib import Path
from time import perf_counter_ns

import torch

import inventory_panels as panels
from inventory_loss import Candidate, Chat, classes, noun_facts, whole_chat
from owner_choice import plain
from unittest.mock import patch


class Traced(Candidate):
    """Collect evidence during a separate untimed replay of the same reader."""
    def reset(self):
        self.trace = None

    def reply(self, raw):
        proposal = classes.agree(m.predict(raw) for m in self.models)
        counted = classes.count(proposal, self.index)
        self.trace = dict(proposal=proposal, included=None)
        if counted is not None:
            self.trace["included"] = [bool(path) for _, _, path in counted.parts]
            return str(counted.total), counted.explain(self.index)


def one(chat, script, *, trace=False):
    chat.reply("reset")
    if not whole_chat.cleared(chat) or chat.local or chat.scale.assist:
        raise ValueError("Unexpected session state")
    replies, events = [], []
    start = perf_counter_ns()
    for line in script:
        if trace:
            chat.candidate.trace = None
        replies.append(chat.reply(line))
        if trace:
            events.append(chat.candidate.trace)
    return dict(replies=replies, basis=chat.basis, ns=perf_counter_ns()-start), events


def run():
    from experiments import inventory_reference as fresh

    rows = fresh.schedule()
    index = noun_facts.load()
    models = {k: panels.build(k) for k in panels.ARMS}
    inputs = [s for pair in rows for s in (" ".join(pair), *pair)]
    checks = {k: panels.native.parity(cpu, native, inputs) for k, (cpu, native, _) in models.items()}
    candidates = {k: Candidate(native, index) for k, (_, native, _) in models.items()}
    selected = panels.fit.SELECTED
    cpu = models[selected][0]
    candidates["torch"] = Candidate(cpu, index)
    chats = dict(plain=Chat())
    chats.update({k: Chat(candidate=v) for k, v in candidates.items()})
    arms = tuple(chats)
    for chat in chats.values():
        chat._load()
        chat.problems._models()
        chat.reply(whole_chat.QUESTION)
    runs = {}
    for mode in ("single", "split"):
        prompts = [(" ".join(pair),) if mode == "single" else pair for pair in rows]
        sessions = {k: [] for k in arms}
        for i, prompt in enumerate(prompts):
            start = i % len(arms)
            for k in arms[start:]+arms[:start]:
                session, _ = one(chats[k], prompt)
                sessions[k].append(session)
        traces = {}
        for k, candidate in candidates.items():
            chat = Chat(candidate=Traced(candidate.models, index))
            traces[k] = []
            for i, prompt in enumerate(prompts):
                observed, history = one(chat, prompt, trace=True)
                if dict(observed, ns=None) != dict(sessions[k][i], ns=None):
                    raise ValueError("Evidence replay changed a reply")
                traces[k].append(history)
        if traces["torch"] != traces[selected]:
            raise ValueError("Changed inventory evidence under Rust")
        for a, b in zip(sessions["torch"], sessions[selected], strict=True):
            if dict(a, ns=None) != dict(b, ns=None):
                raise ValueError("Changed full reply under Rust")
        runs[mode] = dict(sessions=sessions, traces=traces)
    return dict(inputs=fresh.INPUTS, receipts=panels.PINS, checks=checks, runs=runs,
                setup={k: m[2] for k, m in models.items()})


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (patch.object(sys, "path", [*sys.path, str(Path(__file__).resolve().parents[1])]),
          plain.offline(), torch.inference_mode()):
        print(json.dumps(run()))
