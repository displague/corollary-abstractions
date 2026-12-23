"""Run Chat and controls before interpreting any answers. See VERBS.md."""
import argparse
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments import public_chat
from experiments.owner_choice import learn, plain, report
from . import in_chat, live, live_score, observer_reference, observer_retention
from . import observer_score, observer_sessions as old, observer_vote as vote
from . import verbs, verbs_reference as blind


ARMS = ("plain", "prior", "old-sparse", *verbs.VARIANTS)


def reset(chat):
    old.reset(chat)
    c = chat.candidate
    if isinstance(c, verbs.Candidate) and (c.judgment or c.frame):
        raise ValueError("Judgment survived reset")


def trace(chat, lines):
    turns, events = [], []
    c = chat.candidate
    for text in lines:
        before = c.index
        answer, _ = in_chat.message(chat, text)
        turns.append((answer, False))
        if c.index == before:
            events.append(None)
            continue
        event = old.state(chat)
        if isinstance(c, verbs.Candidate):
            event.update(frame=vars(c.frame) if c.frame else None, judgment=c.judgment)
            if hasattr(c, "counted"):
                event["basis"] = chat.basis
        events.append(event)
    reset(chat)
    return turns, events


def create():
    import expression_engine
    baseline = json.loads((public_chat.WEIGHTS/"public_default.json").read_bytes())["checkpoints"]
    if public_chat.files("default") != baseline or expression_engine.backend() != "rust":
        raise ValueError("Default chat or backend changed")
    start = perf_counter_ns()
    dictionary = verbs.Dictionary()
    split = perf_counter_ns()
    prior = vote.Factory()
    prior_end = perf_counter_ns()
    earlier, panel, singles = verbs.readers()
    done = perf_counter_ns()
    if not isinstance(prior.panel, vote.Fused):
        raise ValueError("Missing old vote")
    factory = verbs.Factory(prior=prior, panel=panel, singles=singles, dictionary=dictionary)
    return factory, earlier, dict(dictionary_ms=(split-start)/1e6, prior_ms=(prior_end-split)/1e6,
                                 readers_ms=(done-prior_end)/1e6, probes=panel.qualification,
                                 lexicon=verbs.CACHE_PIN, ledger=verbs.PIN, torch=str(torch.__version__),
                                 default=live_score.digest(baseline), expressions=expression_engine.backend(),
                                 python=sys.version.split()[0], threads=torch.get_num_threads())


def capture():
    from dialogue import Chat

    factory, earlier, header = create()
    prompts = blind.schedule()
    lines = sorted({s for p in prompts for s in p})
    header["checked"] = vote.compare(factory.panel, lines)
    header["singles"] = {
        k: verbs.model.scope_native.compare(p.models[0], lines)
        for k, p in factory.singles.items()
    }
    for line in lines:
        tokens = learn.tokenize(line)
        if earlier(tokens) != factory.panel.reference(tokens):
            raise ValueError("Single calls differ from Python")
    previous = factory.prior()
    previous.variant = "sparse"
    chats = dict(plain=Chat(), prior=Chat(candidate=factory.prior()), **{"old-sparse": Chat(candidate=previous)})
    for method in verbs.VARIANTS:
        chats[method] = Chat(candidate=factory(method))
    if tuple(chats) != ARMS:
        raise ValueError("Changed live controls")
    return collect(blind.INPUTS, prompts, header, chats, factory, "minilm")


def collect(inputs, prompts, header, chats, factory, selected, *, reference=None):
    """Rotate all readers on identical prompts and verify the selected path against Python."""
    from dialogue import Chat

    arms = tuple(chats)
    if arms[0] != "plain" or selected not in arms[1:]:
        raise ValueError("Invalid method ordering")
    for chat in chats.values():
        old.prepare(chat)
    methods = {k: [] for k in chats}
    elapsed = {k: [] for k in chats}
    counters = (factory.panel.calls, factory.panel.fallbacks)
    for j, prompt in enumerate(prompts):
        first = j % len(arms)
        for k in arms[first:]+arms[:first]:
            chat = chats[k]
            methods[k].append(live.capture(lambda p: old.batch(chat, p)[0], prompt))
            start = perf_counter_ns()
            reset(chat)
            elapsed[k].append(dict(ns=perf_counter_ns()-start))
    header.update(calls=factory.panel.calls-counters[0], retries=factory.panel.fallbacks-counters[1],
                  resets={k: report.timing(v) for k, v in elapsed.items()})
    if header["calls"] <= header["retries"]:
        raise ValueError("Missing native calls")
    traces = {}
    for k in arms[1:]:
        traces[k] = []
        for prompt, timed in zip(prompts, methods[k], strict=True):
            turns, events = trace(chats[k], prompt)
            if turns != timed["replies"]:
                raise ValueError("Timed output changed")
            traces[k].append(events)
    check = Chat(candidate=reference if reference is not None else
                 verbs.Candidate(factory.prior(), factory.panel.reference, factory.dictionary))
    old.prepare(check)
    for j, prompt in enumerate(prompts):
        turns, events = trace(check, prompt)
        if turns != methods[selected][j]["replies"] or events != traces[selected][j]:
            raise ValueError("Changed history under Rust")
    return dict(inputs=inputs, header=header, methods=methods, traces=traces)


def probes(factory):
    from dialogue import Chat
    fact = "I counted 13 buttons in Eve's purse."
    other = "I counted 25 buttons in Ben's purse."
    query = "How many buttons are in Eve's purse?"
    middle = "I like the color green."
    trials = {
        "detour": (fact, other, middle, query),
        "hypothetical": (fact, other, "If Eve had 21 buttons in her purse, it might tear.", query),
        "unknown_owner": (fact, other, "For Fay's purse, I confirmed 21 buttons but Tom disputed it.", query),
        "unknown_item": (fact, other, "For Eve's jar, I approved 21 buttons but Tom disputed it.", query),
        "missing": (fact, other, "I confirmed 21 while Tom disputed it.", query),
    }
    examples = {}
    for name, script in trials.items():
        chat = Chat(candidate=factory())
        turns, events = trace(chat, script)
        answers = [t[0] for t in turns]
        state = events[2] or {}
        heard = state.get("heard")
        examples[name] = dict(lines=script, answers=answers, success=live_score.number(*turns[-1]) == 13,
                              edited=bool(state.get("selected")), heard=heard,
                              inserted=bool(heard and heard["act"] == "assert" and heard in state["lines"]),
                              reset=True)
    return examples


def opened(factory, stem, rows, keys):
    from dialogue import Chat
    chat = Chat(candidate=factory())
    old.prepare(chat)
    prompts = list(live.schedule(rows))
    labels = live_score.expected(rows, keys)
    outputs, unsafe, wrong, setup = [], [], [], []
    for i, prompt in enumerate(prompts):
        turns, events = trace(chat, prompt)
        outputs.append(turns)
        if i % 4 == 0 and any(e and e["selected"] for e in events[:2]):
            setup.append(i)
        if i % 2 == 0 and events[2] and events[2]["selected"]:
            row, = events[2]["selected"]
            x = labels[i]
            pos = keys[i//8]["targets"][x["order"]] ^ x["order"]
            if not x["edit"]:
                unsafe.append(i)
            elif not events[pos] or row["evidence"] != [events[pos]["index"], events[2]["index"]]:
                wrong.append(i)
    values = [live_score.number(*row[-1]) for row in outputs]
    before = json.loads((verbs.model.fit.ROOT/("observer_"+stem+".json")).read_bytes())
    prior = before["methods"]["linked"]["primary"]["total"]["codes"]
    scores = live_score.score(values, labels)
    codes = scores["total"]["codes"]
    return dict(scores=scores, prior=prior, transcript=live_score.digest(outputs), control_edits=unsafe,
                wrong_target=wrong, setup_edits=setup,
                gained=sum(a != "+" and b == "+" for a, b in zip(prior, codes, strict=True)),
                lost=sum(a == "+" and b != "+" for a, b in zip(prior, codes, strict=True)))


def retention(method="minilm", *, setup=None):
    readers, _, header = create() if setup is None else setup
    header["method"] = method

    def factory():
        return readers(method)

    return dict(header=header, old=observer_retention.run(factory), probes=probes(factory),
                earlier=opened(factory, "previous", live.read("live_blind.json", live.INPUTS),
                               live.read("live_keys.json", live_score.KEYS)),
                observer=opened(factory, "fresh", observer_reference.rows(), observer_score.keys()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("capture", "retention", "layered"))
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        mode = parser.parse_args().mode
        result = capture() if mode == "capture" else retention("layered" if mode == "layered" else "minilm")
        print(json.dumps(result))
