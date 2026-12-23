"""Score complete offline Chat replays on opened material, including every previous error."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import boundary_counts as boundary
import count_source_score as score
from count_source_score import capture, loss, panels, old, timing
from owner_choice import plain

ROOT = Path(__file__).resolve().parent
ROLE = loss.role_session


def public(strategy):
    # Observe status after ordinary timing. No task or ground truth reaches the reader.
    reader = ROLE._reply
    events = []

    def record(chat, raw, target, suite):
        result = reader(chat, raw, target, suite)
        candidate = chat.candidate
        events.append((candidate is not None, result.status, chat.basis, candidate.trace if candidate else None))
        return result

    with patch.object(ROLE, "_reply", record):
        session = ROLE._run(strategy, boundary.factory, loss.whole_chat)
    if len(events) != 3500:
        raise ValueError("Missing public comparison")
    new_errors, correct = set(), set()
    for i in range(1750):
        a, b = sorted(events[2*i:2*i+2], key=lambda row: row[0])
        if a[0] or not b[0]:
            raise ValueError("Unpaired comparison")
        if a[1] == "unscored" and b[1] == "wrong":
            new_errors.add(i)
        if b[1] == "correct":
            correct.add(i)
    if len(new_errors) != session["overall"]["unscored_to_wrong_number"]:
        raise ValueError("Wrong number accounting changed")
    return dict(report=session, traces=ROLE._digest(events)), new_errors, correct


def confirmed(event, lines, expected, index):
    if not event:
        return False
    category, items = expected["proposal"]
    return (event["prior"] is (len(lines) == 2) and event["source"] == lines[0]
            and event["target"] == category and [[n, item] for n, item, _, _ in event["parts"]] == items
            and [bool(p[3]) for p in event["parts"]] == expected["included"]
            and all(index.path(term, event["query"]) == path for _, _, term, path in event["parts"]))


def responses(strategy, pairs, truth, expected, index):
    chat = boundary.factory(strategy)
    chat._load()
    chat.problems._models()
    if chat.reader != "loaded" or chat.problems.status != "loaded":
        raise ValueError("Missing ordinary readers")
    chat.reply(loss.whole_chat.QUESTION)
    output = {}
    for name, schedule in capture.schedules(pairs).items():
        sessions = [capture.session(chat, lines) for lines in schedule]
        values = [loss.public_chat.extract(s["replies"][-1]) for s in sessions]
        n, evidence, changes = len(expected), [], []
        for i, (lines, row) in enumerate(zip(schedule, sessions, strict=True)):
            event = row["traces"][-1]
            if event:
                if event["source"] not in row["basis"] or event["total"] != values[i]:
                    raise ValueError("Trace disagrees with reply")
                if (event["query"] != event["target"] or any(a != b for _, a, b, _ in event["parts"])):
                    changes.append(i+1)
            if i < n:
                evidence.append("+" if name != "removed" and values[i] == truth[i]
                                and confirmed(event, lines, expected[i], index) else ".")
        output[name] = dict(strict=score.marks(values, truth, n),
                            evidence="".join(evidence), supported=evidence.count("+"),
                            supported_pairs=sum(evidence[j:j+2] == ["+", "+"] for j in range(0, n, 2)),
                            transformations=changes,
                            first=sum(len(s["replies"]) == 2 and loss.public_chat.extract(s["replies"][0])
                                      is not None for s in sessions),
                            digest=ROLE._digest([dict(s, ns=None) for s in sessions]), timing=timing(sessions))
    return output


def run():
    policies, setup, fast = capture.load()
    prior = policies["selected"]
    early = (old.fresh.schedule(), *old.labels(old.fresh.rows(), old.pinned("inventory_context_keys.json", old.KEY)))
    later = (capture.pairs(ROOT/"count_source_blind.json"),
             *score.key(old.pinned("count_source_blind.json", score.INPUT), old.pinned("count_source_keys.json", score.KEY)))
    previous, errors, previous_correct = public(prior)
    retained = json.loads((ROOT/"results/count_source_selected.json").read_bytes())
    if (len(errors) != 99 or previous["report"]["scripts"] != retained["public"]["scripts"]
            or previous["report"]["overall"]["candidate"]["outputs_sha256"]
            != retained["public"]["overall"]["candidate"]["outputs_sha256"]):
        raise ValueError("Earlier errors changed")
    arms = {method: boundary.Strategy(prior, method) for method in ("suffix", "whole", "last")}
    arms.update(single=boundary.Strategy(prior, "suffix", False),
                torch=boundary.Strategy(policies["torch"], "suffix"))
    study = {}
    for name, strategy in arms.items():
        before = [(m.calls, m.fallbacks) for m in fast]
        result, wrong, correct = public(strategy)
        earlier = responses(strategy, *early, prior.index)
        recent = responses(strategy, *later, prior.index)
        chat = boundary.factory(strategy)
        controls = [capture.session(chat, [question]) for _, question, _ in loss.CASES]
        numbers = [loss.public_chat.extract(s["replies"][0]) for s in controls]
        study[name] = dict(**result, earlier=earlier, recent=recent,
                           controls=dict(digest=ROLE._digest([dict(s, ns=None) for s in controls]),
                                         values=[None if v is None else str(v) for v in numbers]),
                           kept=len(errors & wrong), removed=len(errors-wrong), created=len(wrong-errors),
                           repaired=len(errors & correct), now_unscored=len(errors-wrong-correct),
                           lost_correct=len(previous_correct-correct), new_correct=len(correct-previous_correct),
                           usage=[dict(seed=m.seed, calls=m.calls-c, retries=m.fallbacks-f)
                                  for m, (c, f) in zip(fast, before, strict=True)])
    candidate, selected = study["torch"], study["suffix"]
    if (candidate["report"]["scripts"] != selected["report"]["scripts"]
            or candidate["traces"] != selected["traces"]
            or candidate["controls"] != selected["controls"]
            or candidate["report"]["overall"]["candidate"]["outputs_sha256"]
            != selected["report"]["overall"]["candidate"]["outputs_sha256"]):
        raise ValueError("Public or script behavior changed")
    for group in ("earlier", "recent"):
        for mode, values in candidate[group].items():
            if values["digest"] != selected[group][mode]["digest"]:
                raise ValueError("Conversation changed")
    return dict(setup=setup, study=study, earlier_errors=ROLE._digest(sorted(errors)),
                inputs=[old.fresh.INPUTS, score.INPUT], fits=panels.PINS["masked"])


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
