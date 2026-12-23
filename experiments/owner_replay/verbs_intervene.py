"""Post-score diagnostics only. Keyed frames must never enter a blind run."""
from dataclasses import replace
from itertools import combinations
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import live_score, observer_sessions, verbs, verbs_audit, verbs_inputs, verbs_score


MODES = ("natural", "heads", "acts", "initial", "revision", "all")


def supply(predicted, annotated, step, mode):
    if mode == "heads":
        return replace(predicted, box=annotated.box)
    if mode == "acts":
        return replace(predicted, act=annotated.act, mine=annotated.mine, theirs=annotated.theirs)
    if mode == "all" or mode == ("initial" if step < 2 else "revision"):
        return annotated
    if mode not in MODES:
        raise ValueError("Invalid intervention")
    return predicted


def annotation(tokens, key, label, step):
    def address(word):
        positions = [i for i, t in enumerate(tokens, 1) if t.casefold() == word.casefold()]
        if len(positions) != 1:
            raise ValueError(f"Expected one occurrence of {word}")
        return positions[0]

    review = step == 2
    fact = key["facts"][label["target"] if review else step]
    return verbs.Frame(("review_" if review else "") + key["kind"], address(fact["owner"]),
                       address(fact["box"]), label["mine"] if review else 0,
                       label["theirs"] if review else 0)


def shortcuts(rows, keys):
    items = [(r["id"], signs, branch) for r, k in zip(rows, keys, strict=True)
             for signs, branch in verbs_inputs._branches(r, k, {}).items()]
    simple = sum([i+2 for i, t in enumerate(b.tokens) if t.casefold() == "i"] == [b.mine]
                 for _, _, b in items)
    same = []
    for (i, left, a), (j, right, b) in combinations(items, 2):
        if i == j:
            continue
        swaps = dict(total=0, reversed_roles=0, fixed_verbs=0, exact=0)
        verbs_inputs._swap(a, b, swaps)
        if swaps["exact"]:
            same.append(dict(first=i, second=j, changed_sign=left[0] != right[0]))
    return dict(total=len(items), after_i=simple, subject_exchanges=same)


def run():
    rows = verbs_score.test.rows()
    keys = verbs_score.live.read("verbs_keys.json", verbs_score.KEYS)
    labels = verbs_score.expected(rows, keys)
    prompts = verbs_score.test.schedule()
    saved = json.loads((verbs.model.fit.ROOT/"verbs_transfer.json").read_bytes())
    factory = verbs.Factory()
    diagnostics = replay(rows, keys, labels, prompts, factory, saved, "minilm", MODES, supply)
    return dict(diagnostics=diagnostics, shortcuts=shortcuts(rows, keys), sensitivity=sensitivity(saved, keys),
                inputs=verbs_score.test.INPUTS, keys=verbs_score.KEYS, digest=saved["digest"])


def replay(rows, keys, labels, prompts, factory, saved, arm, modes, intervene, *, track_insertions=False):
    """Run label interventions only on opened studies. Require the untouched path first."""
    from dialogue import Chat
    if not modes or modes[0] != "natural" or len(set(modes)) != len(modes):
        raise ValueError("Missing natural control or repeated mode")
    diagnostics = {}
    for mode in modes:
        candidate = factory()
        chat = Chat(candidate=candidate)
        observer_sessions.prepare(chat)
        sessions, traces = [], []
        for i, (prompt, label) in enumerate(zip(prompts, labels, strict=True)):
            calls = []

            def substitute(tokens):
                step = len(calls)
                if step >= 3 or tokens != learn.tokenize(prompt[step]):
                    raise ValueError("Turn skipped or consumed out of order")
                calls.append(step)
                predicted = factory.panel(tokens)
                if mode == "natural":
                    return predicted
                return intervene(predicted, annotation(tokens, keys[i//8], label, step), step, mode)

            candidate.reader = substitute
            turns, events = verbs_score.verbs_sessions.trace(chat, prompt)
            if len(calls) != 3:
                raise ValueError("Missing numeric reading")
            sessions.append(dict(replies=turns))
            traces.append(events)
        answers = [live_score.number(*s["replies"][-1]) for s in sessions]
        result = verbs_score.measure(answers, labels)
        audit = verbs_audit.trace(rows, keys, labels, traces, sessions)
        digest = live_score.digest([s["replies"] for s in sessions])
        if mode == "natural" and (digest != saved["methods"][arm]["transcripts"]
                                  or audit != saved["audit"][arm]):
            raise ValueError("Natural control differs from the frozen study")
        diagnostics[mode] = dict(scores=result, sources=audit["sources"], judgments=audit["judgments"],
                                 setup=audit["setup"], transcripts=digest,
                                 stale=sum(x["changed"] and n == x["prior"]
                                           for n, x in zip(answers, labels, strict=True)))
        if track_insertions:
            diagnostics[mode]["rejected"] = rejected_insertions(audit, labels)
    return diagnostics


def rejected_insertions(audit, labels):
    """Each proposal appears with two questions. Count it only on the first."""
    inserted = [m["first_session"] for m in audit["mistakes"] if m["inserted"]]
    if (len(inserted) != audit["judgments"]["inserted"] or len(set(inserted)) != len(inserted)
            or any(i % 2 or not 0 <= i < len(labels) for i in inserted)):
        raise ValueError("Insertion trace does not match proposals")
    return dict(inserted=sum(not labels[i]["user"] for i in inserted),
                proposals=sum(not x["user"] for x in labels[::2]))


def sensitivity(saved, keys):
    sensitivity = {}
    for method, data in saved["methods"].items():
        codes = data["reviewed"]["codes"]
        sensitivity[method] = {}
        for group, keep in (("now", lambda k: k["kind"] == "now"),
                            ("limit", lambda k: k["kind"] == "limit"),
                            ("without_proposals_3_8_13", lambda k: k["id"] not in (3, 8, 13))):
            subset = [c for i, c in enumerate(codes) if keep(keys[i//8])]
            sensitivity[method][group] = dict(total=len(subset), right=subset.count("+"),
                                              wrong=subset.count("-"), unscored=subset.count("?"))
    return sensitivity


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
