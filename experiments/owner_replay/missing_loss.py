"""Replay the opened targets with and without their source. See MISSING.md."""
from collections import Counter
from dataclasses import replace
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import items_audit, items_reference, items_score, judges, live, live_score
from . import observer_audit, speech, speech_opened, verbs_score, verbs_sessions


ARMS = ("pointed", "extended", "grounded", "items")
MODES = ("natural", "veto", "bit", "first", "none")
RESULTS = judges.fit.DIRECTORY.parent


def intervene(frame, mode, turn, proposal):
    """Change only admission to the counted reader. Never repair a review."""
    if mode not in MODES:
        raise ValueError("Unknown intervention")
    if not speech.eligible(frame) or mode == "natural":
        return frame
    if mode == "bit" and turn < proposal:
        # As in speech.Decision, 'now' only enables observe(). The counted
        # reader still predicts the actual property, even for limits.
        return replace(frame, act="now") if frame.act == "other" else frame
    if (mode == "first" and turn == 1) or (mode == "veto" and turn < proposal):
        return frame
    return replace(frame, act="other")


def capture(factory, arm, prompts, mode, *, reference=False):
    from dialogue import Chat

    candidate = factory(arm, reference=reference)
    if mode != "natural":
        read = candidate.reader
        if mode == "bit" and isinstance(read, speech.Decision):
            read = read.original
        proposal = len(prompts[0])-1

        def decision(tokens):
            return intervene(read(tokens), mode, candidate.index, proposal)

        candidate.reader = decision
    chat = Chat(candidate=candidate)
    verbs_sessions.old.prepare(chat)
    return [verbs_sessions.trace(chat, lines) for lines in prompts]


def sourced(run, story, key, label, branch, dropped):
    """The right number must come from the right row, occurrences and quote."""
    turns, states = run
    slot = label["slot"]
    if dropped and slot == label["target"]:
        return False
    amount, kind = label["answer"], key["kind"]
    pos = 0 if dropped else slot
    if live_score.number(*turns[-1]) != amount or not states[pos]:
        return False
    indices = [states[pos]["index"]]
    quotes = [story["facts"][slot]]
    if label["changed"]:
        indices.append(states[-2]["index"])
        quotes.append(branch)
    last = states[-1]
    return (observer_audit.grounded(last, indices, amount, kind)
            and items_audit.aligned(last["selected"][0], key["facts"][slot], kind, amount)
            and items_audit.quoted(last, quotes))


def inserted(step):
    heard = step["heard"]
    return bool(heard and heard["act"] == "assert" and heard in step["lines"])


def writes(pair, label, counts):
    """Inspect one proposal before grading the two independent continuations."""
    if len(pair) != 2 or any(a[:-1] != b[:-1] for a, b in zip(*pair, strict=True)):
        raise ValueError("Different histories before asking")
    turns, states = pair[label["target"]]
    step = states[-2]
    added = inserted(step)
    value = live_score.number(*turns[-1])
    repeated = (added and value == label["fresh"] and states[-1] is not None
                and states[-1]["selected"] == [step["heard"]])
    counts.update(branches=1, attempts=step["addresses"] is not None, inserts=added,
                  edits=bool(step["selected"]), target_spoken=value is not None,
                  insert_spoken=repeated, insert_hidden=added and value is None,
                  insert_other_answer=added and value is not None and not repeated,
                  insert_acknowledged=added and live_score.number(*turns[-2]) == label["fresh"])


def score(runs, stories, keys, labels, dropped, before=None):
    """Track each positive by session, so gains cannot cancel silent losses."""
    if len(runs) != len(labels) or len(runs) != 8*len(stories):
        raise ValueError("Incomplete study")
    proposals = {k: Counter() for k in ("approved", "rejected")}
    answers = {k: Counter(total=0, right=0, wrong=0, unscored=0, sourced=0)
               for k in (("other",) if dropped else ("other", "changed", "kept"))}
    supported = set()
    for i, (run, x) in enumerate(zip(runs, labels, strict=True)):
        if i % 2 == 0:
            writes(runs[i:i+2], x, proposals["approved" if x["user"] else "rejected"])
        if dropped and x["target"] == x["slot"]:
            continue
        story = stories[i//8]
        branch = story["branches"][(i//2) % 4]
        group = "other" if x["slot"] != x["target"] else "changed" if x["user"] else "kept"
        value = live_score.number(*run[0][-1])
        answer = answers[group]
        answer["total"] += 1
        answer["unscored" if value is None else "right" if value == x["answer"] else "wrong"] += 1
        if sourced(run, story, keys[i//8], x, branch, dropped):
            supported.add(i)
            answer["sourced"] += 1
    if before is None:
        before = supported
    return dict(digest=live_score.digest(runs), **proposals, answers=answers,
                retained=len(supported & before), gained=len(supported-before),
                lost=len(before-supported)), supported


def binding(row):
    return tuple(row[k] for k in (*items_audit.ROLES, "kind"))


def diagnose(factory, arm, stories, keys, labels, intact, dropped):
    """Distinguish the sentence decision from a collision in the actual store."""
    totals = Counter(changed_attempt=0, changed_addresses=0, eligible=0, reviews=0, attempted=0,
                     rejected_duplicate=0, rejected_insert_both=0)
    cases = []
    for i in range(0, len(labels), 2):
        story, key = stories[i//8], keys[i//8]
        target = key["target"]
        j = i+target
        x = labels[j]
        branch = (i//2) % 4
        tokens = learn.tokenize(story["branches"][branch])
        base = factory.base.joint.panel(tokens)
        totals["eligible"] += speech.eligible(base)
        totals["reviews"] += base.act in ("review_now", "review_limit")
        full, missing = intact[j][1][-2], dropped[j][1][-2]
        totals["changed_attempt"] += (full["addresses"] is None) != (missing["addresses"] is None)
        totals["changed_addresses"] += full["addresses"] != missing["addresses"]
        totals["attempted"] += missing["addresses"] is not None
        if not inserted(missing):
            continue
        event = missing["heard"]
        if not speech.eligible(base) or missing["addresses"] is None or missing["judgment"]:
            raise ValueError("Unexpected observation path")
        vote = base if arm == "items" else factory.panels[arm](tokens)
        source = intact[j][1][target]["heard"]
        exact = items_audit.aligned(source, key["facts"][target], key["kind"], x["prior"])
        duplicate = bool(source and source in intact[j][1][-3]["lines"] and binding(source) == binding(event))
        question = learn.tokenize(story["questions"][target])
        query, _ = factory.base.joint.prior.sparse.scores(question)
        if not x["user"]:
            totals["rejected_duplicate"] += duplicate and not inserted(full)
            totals["rejected_insert_both"] += inserted(full)
        expected = dict(key["facts"][target], kind=key["kind"])
        cases.append(dict(story=story["id"], branch=branch+1, approved=x["user"],
                          contrast=items_audit.contrast(story, key), original=base.act, vote=vote.act,
                          intact_source="exact" if exact else "misbound" if source else "absent",
                          duplicate=duplicate, intact_insert=inserted(full), query=query,
                          prior=x["prior"], stored={k: event[k] for k in expected},
                          wrong=[k for k in expected if event[k] != expected[k]],
                          target_reply=live_score.number(*dropped[j][0][-1]),
                          proposal=event["count"]))
    return dict(**totals, dropped_insertions=cases)


def verify(arm, intact, dropped, saved, expected):
    if (live_score.digest([t for t, _ in intact]) != saved["methods"][arm]["transcripts"]
            or live_score.digest([s for _, s in intact]) != saved["audit"][arm]["digest"]):
        raise ValueError(f"Changed intact {arm} history")
    if arm in expected and live_score.digest(dropped) != expected[arm]:
        raise ValueError(f"Changed dropped {arm} history")


def run():
    stories = items_reference.rows()
    keys = live.read("items_keys.json", items_score.KEYS)
    labels = verbs_score.expected(stories, keys)
    prompts = items_reference.schedule()
    shortened = [(p[1-x["target"]], *p[2:]) for p, x in zip(prompts, labels, strict=True)]
    saved = json.loads((RESULTS/"judges_items.json").read_bytes())
    if saved["inputs"] != items_reference.INPUTS or saved["keys"] != items_score.KEYS:
        raise ValueError("Wrong intact writer")
    expected = {"items": speech_opened.prior("items")["dropped"]["items"]["digest"]}
    for arm, name in (("pointed", "judges"), ("grounded", "lexical")):
        expected[arm] = json.loads((RESULTS/f"{name}_retention.json").read_bytes())["dropped"]["digest"]
    factory = judges.Factory()
    methods = {}
    for arm in ARMS:
        intact = capture(factory, arm, prompts, "natural")
        dropped = capture(factory, arm, shortened, "natural")
        verify(arm, intact, dropped, saved, expected)
        if dropped != capture(factory, arm, shortened, "natural", reference=True):
            raise ValueError(f"Changed dropped {arm} reference path")
        report = dict(routes=diagnose(factory, arm, stories, keys, labels, intact, dropped))
        for name, scripts, natural in (("intact", prompts, intact), ("dropped", shortened, dropped)):
            cells = report[name] = {}
            cells["natural"], supported = score(natural, stories, keys, labels, name == "dropped")
            for mode in MODES[1:]:
                runs = capture(factory, arm, scripts, mode)
                cells[mode], _ = score(runs, stories, keys, labels, name == "dropped", supported)
        methods[arm] = report
    return dict(inputs=items_reference.INPUTS, keys=items_score.KEYS, variants=judges.VARIANTS,
                checked_dropped=expected, methods=methods)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
