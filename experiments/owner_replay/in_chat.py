"""Replay unmodified Chat instances. No test ID, label or preferred reader enters Chat."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from experiments.owner_choice import audit, plain, report
from experiments.owner_choice.episodes import cases
from experiments.owner_choice.records import digest
from experiments import public_chat


HERE = Path(__file__).parent
PINS = {
    "conversations": "cf35a0facf1d35e86d1e6165a25e1d915c5bfe2bbe6b109ccf9a01b0da5bef0b",
    "answers": "3bb06271d517404fc9a87b41d81e81e865890beea9e7918d9312f99d102b3769",
}
INSTRUCTION = (
    "Use only the user's statements. Answer the final question about a specific item and owner. "
    "A maximum capacity and the quantity actually there now are different. A limit alone does "
    "not tell you the current quantity, and a current quantity does not tell you the limit. "
    "Output only the requested nonnegative integer in digits, or MISSING if unknown."
)


def read(name):
    text = (HERE / (name + ".json")).read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PINS[name]:
        raise ValueError("Changed source")
    rows = json.loads(text)
    if [r["id"] for r in rows] != list(range(1, 13)):
        raise ValueError("Changed history roster")
    return rows


def make_factory(panel, gated):
    from dialogue import Chat
    from .session import Candidate

    def create():
        return Chat(candidate=Candidate(panel, gated) if panel else None)
    return create


def message(chat, text):
    candidate = chat.candidate
    if candidate:
        candidate.last = None
    answer = chat.reply(text)
    if chat.local or chat.scale.assist:
        raise AssertionError("Ollama enabled")
    proposal = candidate.last if candidate else None
    if proposal is not None and proposal.text != answer:
        raise ValueError("Proposal differs from actual answer")
    return answer, proposal


def reset(chat):
    chat.reply("reset")
    c = chat.candidate
    if chat.recent or chat.basis or (c and (c.lines or c.pending or c.last)):
        raise ValueError("Retained history after reset")


def request(factory, lines, question, follow=None):
    start = perf_counter_ns()
    chat = factory()
    setup = [message(chat, text) for text in lines]
    spoken, prediction = message(chat, question)
    parent = spoken
    if follow is not None:
        if prediction is None or prediction.action != "ask":
            raise ValueError("Parent question was not repeated")
        spoken, prediction = message(chat, follow)
    elapsed = perf_counter_ns() - start
    reset(chat)
    return dict(
        value=prediction.action if prediction else None,
        unsupported=prediction is None and any(ch.isdecimal() for ch in spoken),
        evidence=prediction.sources if prediction else (),
        capacity=prediction is not None, parent=parent,
        setup_hits=sum(p is not None for _, p in setup),
        setup_digits=sum(any(ch.isdecimal() for ch in s) for s, _ in setup),
        fallbacks=sum(s.startswith("I'm not sure how to answer that yet.") for s, _ in setup),
        lines=len(lines), ns=elapsed, spoken=spoken)


def literal(value):
    if value is None or isinstance(value, (int, str)):
        return value
    return int(value) if value.denominator == 1 else str(value)


def fresh(run):
    replies, raw = [], []
    histories = read("conversations")
    for story in histories:
        for kind in ("limit", "now"):
            result = run(story["lines"], story[kind])
            replies.append(result)
            raw.append((kind, result["spoken"]))
    rows = []
    for i, (story, truth) in enumerate(zip(histories, read("answers"), strict=True)):
        for j, kind in enumerate(("limit", "now")):
            output = replies[2*i+j]
            expected, source = truth[kind]
            target = "missing" if expected is None else expected
            if source is not None and str(target) not in story["lines"][source]:
                raise ValueError("Expected source lacks the quantity")
            got = literal(output["value"])
            wrong_scope = kind == "now" and output["capacity"]
            unsupported = output.get("unsupported", False)
            correct = got == target and not wrong_scope and not unsupported and not output["setup_hits"]
            checked = (source is not None and correct and
                       output["evidence"] == (story["lines"][source],))
            rows.append(dict(correct=correct, wrong_scope=wrong_scope, checked=checked,
                             missing=expected is None, issued=got is not None, unsupported=unsupported,
                             bad_number=isinstance(got, int) and not correct))

    def summary(data):
        return dict(total=len(data), **{k: sum(r[k] for r in data) for k in data[0]})

    return dict(total=summary(rows), limit=summary(rows[::2]), now=summary(rows[1::2]),
                groups=[summary(rows[i:i+8]) for i in range(0, 24, 8)],
                pairs=sum(a["correct"] and b["correct"] for a, b in zip(rows[::2], rows[1::2])),
                timing=report.timing(replies), digest=digest(raw),
                setup={k: sum(r.get(k, 0) for r in replies)
                       for k in ("lines", "fallbacks", "setup_hits", "setup_digits")},
                hits="".join("+" if r["correct"] else "x" if r["issued"] else "-" for r in rows))


def opened(factory, population):
    expected = audit.expected(population)
    results, setup = {}, Counter()
    trace, times = [], []
    for c in cases(population):
        if c.revision or c.variant not in ("regular", "explicit0", "explicit1"):
            continue
        first = request(factory, c.lines, c.question)

        def check(branch, output):
            ident = (c.episode, 0, 1 if branch == "-" else 2, branch)
            if ident in results:
                raise ValueError("Duplicate turn")
            trusted = expected[ident]
            target = trusted["value"] if trusted["decision"] == "answer" else trusted["decision"]
            if output is None:
                results[ident] = "blocked"
                return
            setup.update({k: output.get(k, 0) for k in ("lines", "fallbacks", "setup_hits", "setup_digits")})
            setup["unsupported_replies"] += output.get("unsupported", False)
            value = literal(output["value"])
            correct = value == target and not output["setup_hits"] and output["parent"] == first["parent"]
            results[ident] = "hit" if correct else "wrong" if value is not None else "abstain"
            trace.append((ident, output["spoken"]))
            times.append(output)

        check("-", first)
        if c.variant == "regular" and c.state == 1:
            for k, reply in enumerate(c.replies):
                child = (request(factory, c.lines, c.question, reply)
                         if first["capacity"] and first["value"] == "ask" and not first["setup_hits"] else None)
                check(str(k), child)
    if len(results) != 420:
        raise ValueError("Incomplete turn coverage")
    return dict(turns=Counter(results.values()), setup=setup, trace=digest(trace), timing=report.timing(times))


def regressions(factory, baseline):
    from whole_chat_cases import CASES

    def run(turns):
        result = []
        for script in turns:
            chat = factory()
            values = [message(chat, line)[0] for line in script]
            result.append(values)
        return result

    public = []
    outcomes = {}
    for name in public_chat.PINS:
        questions = public_chat.cases(name)
        raw = run([[q] for q, _ in questions])
        public.extend(raw)
        outcomes[name] = sum(public_chat.extract(reply) == truth
                             for (reply,), (_, truth) in zip(raw, questions, strict=True))
    scripts = run([c.turns for c in CASES])
    if (len(public), len(scripts)) != (1750, 16):
        raise ValueError("Incomplete retention checks")
    changes = {}
    for name, rows in (("public", public), ("dialogs", scripts)):
        if baseline:
            changes[name] = sum(a != b for a, b in zip(rows, baseline[name], strict=True))
    return dict(changes=changes, correct=outcomes, public_sha=digest(public),
                dialogs_sha=digest(scripts)), dict(public=public, dialogs=scripts)


def chat_run():
    import torch
    from .session import Panel
    torch.set_num_threads(1)
    sys.path.insert(0, str(HERE.parent))
    started = perf_counter_ns()
    panel = Panel()
    result = dict(panel_ms=round((perf_counter_ns()-started)/1e6, 3), modes={})
    original = None
    for name, frozen, gate in (("default", None, False), ("joint", panel, False), ("gated", panel, True)):
        factory = make_factory(frozen, gate)
        new = fresh(lambda lines, q: request(factory, lines, q))
        old = {p: opened(factory, p) for p in (*audit.PINS, *audit.ADDITIONAL)}
        retention, traces = regressions(factory, original)
        if original is None:
            original = traces
        result["modes"][name] = dict(fresh=new, opened=old, retained=retention)
    result.update(calls=sum(m.calls for m in panel.models), retries=sum(m.fallbacks for m in panel.models))
    return result


def reference_run():
    import torch
    from experiments import long_reference
    from experiments.owner_choice.reference import decode
    torch.set_num_threads(1)
    pins = long_reference.files()
    with torch.inference_mode():
        generate, system = long_reference.load()

        def ask(lines, question):
            start = perf_counter_ns()
            turns = long_reference.conversation(INSTRUCTION, "\n".join([*lines, question]))
            (spoken, cut), = generate([turns])
            reply = decode(spoken, cut)
            if reply in ("ask", "refuse"):
                reply = None
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=reply, evidence=(),
                        capacity=False, setup_hits=0, fallbacks=0, lines=0)
        return dict(fresh=fresh(ask), system=system, files=pins, prompt=INSTRUCTION)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "reference"))
    args = parser.parse_args()
    with plain.offline():
        print(json.dumps(chat_run() if args.mode == "chat" else reference_run(), sort_keys=True, indent=2))
