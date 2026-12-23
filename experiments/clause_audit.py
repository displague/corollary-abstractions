"""ADR 0148. Opened diagnostic, separate from the sealed comparisons.

Predictions before replay: the ordered reader stores both sourced amounts
on at least four prefixes given the opening and beats the masked reader
there. It identifies more than half the personal targets directly but
still misses at least one exact answer given the opening. At least one
assignment has an unknown token. No ordered assignment encoding repeats
a training example.

All 60 histories go through Chat unchanged, then with only the first
plan vote replaced if reached. Neither run supplies shares, units or a
question decision. Direct panel calls and training overlap use keyed
unit names for tokenization, separately from Chat. Row IDs start at one.
"""
from collections import Counter
from dataclasses import asdict, replace
from fractions import Fraction
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import clause_capture as cap
import clause_fit
import clause_score as grade
import plan_chat as chat
import portion_capture as capture
import portion_fit as fit
from experiments.public_chat import extract


METHODS = ("previous", "repeat", "ordered", "blind")
PEOPLE = chat.prior.PEOPLE


def replay(session, lines, problem=None):
    if problem is None:
        return capture.history(session, lines)["turns"]
    original = session.policy
    plan = ("ratio", *problem.program[1:], problem.target)

    def opening(text):
        # An earlier gate may skip turn one. Never substitute a later vote.
        if session.problems.turn != 1:
            return original.opening(text)
        if text != problem.text:
            raise ValueError("Different opening text")
        return plan

    with patch.object(session, "policy", replace(original, opening=opening)):
        turns = capture.history(session, lines)["turns"]
    if turns[0]["path"].get("plan", plan) != plan:
        raise ValueError("Changed supplied plan")
    return turns


def summarize(rows, histories, keys, pairs):
    prefixes, personal = Counter(), Counter()
    codes, exact, stored = {}, set(), []
    for pair in pairs:
        for group in pair:
            i = group["user"]
            lines, key = histories[i], keys[i]
            first, split = rows[i][:2]
            if any(rows[j][:2] != [first, split] for j in group.values()):
                raise ValueError("Different prefix at fixed evidence")
            problem = grade.opening(lines, key)
            shares = grade.shares(lines, key)
            want = {k: asdict(s) for k, s in shares.items()}
            plan = ("ratio", *problem.program[1:], problem.target)
            expected = asdict(problem), key["source"], key["output"]

            def intact(turn):
                state = turn["state"]
                return (state["problem"], state["source"], state["output"]) == expected

            called = first["path"].get("plan")
            opened = called == plan and intact(first)
            got = split["state"]["shares"]
            both = got == want
            ready = opened and both and intact(split)
            prefixes["total"] += 1
            prefixes["opening_called"] += called is not None
            prefixes["opened"] += opened
            prefixes["assignment_called"] += "portion" in split["path"]
            prefixes["stored_both"] += both
            prefixes["ready"] += ready
            if both:
                stored.append(i+1)
            for owner in PEOPLE:
                prefixes[owner] += got.get(owner) == want[owner]
                j = group[owner]
                last = rows[j][-1]
                decision = last["path"].get("portion")
                asked = decision == ("ask_"+owner, ())
                value = extract(last["reply"])
                answer = problem.compute(shares[owner].amount)[0]
                codes[j] = "?" if type(value) is not Fraction else "+" if value == answer else "-"
                personal["question_called"] += decision is not None
                personal["role"] += asked
                if (codes[j] == "+" and asked and ready and intact(last)
                        and last["state"]["shares"] == want and last["state"]["focus"] == owner):
                    exact.add(j)
    counts = Counter(codes.values())
    personal.update(total=len(codes), right=counts["+"],
                    wrong=counts["-"], unanswered=counts["?"],
                    exact=len(exact), reversals=sum(all(g[p] in exact for g in pair for p in PEOPLE)
                                                    for pair in pairs))
    return dict(prefixes=prefixes, personal=personal, stored_rows=sorted(stored),
                exact_rows=sorted(i+1 for i in exact), outputs=fit.digest(rows))


def probe(panel, histories, keys, kinds, indices, turn, training, view):
    """A direct vote bypasses turn routing. Missing tokenizations stay in the denominator."""
    vocab = panel.models[0].vocab
    seen = {seq for seq, _, _ in training}
    words = {word for seq in seen for word in seq}
    known = {tuple(fit.encode(seq, vocab, view)) for seq in seen}
    distinct, unknown, unseen = set(), set(), set()
    stats, details = Counter(), []
    for i in indices:
        key, lines = keys[i], histories[i]
        seq = fit.tokens(lines[turn], key["source"], key["output"])
        row = dict(row=i+1, tokens=len(seq), kind="assignment" if turn == 1 else kinds[i])
        details.append(row)
        stats["total"] += 1
        if turn == 2 and kinds[i] in PEOPLE:
            stats["personal"] += 1
        if not seq:
            stats["skipped"] += 1
            continue
        ids = tuple(fit.encode(seq, vocab, view))
        distinct.add(ids)
        unknown.update(w for w, v in zip(seq, ids[:len(seq)], strict=True) if v == 1)
        unseen.update(w for w in seq if w not in words)
        row.update(unknown=ids.count(1), unseen=sum(w not in words for w in seq),
                   sequence_match=seq in seen, encoding_match=ids in known)
        for field in ("tokens", "unknown", "unseen", "sequence_match", "encoding_match"):
            stats[field] += row[field]
        stats["rows_with_unknown"] += bool(row["unknown"])
        decision = panel(seq)
        if turn == 1:
            wanted = grade.shares(lines, key)
            links = {s.slot: k for k, s in wanted.items()}
            expected = tuple(links.get(j, "ignore") for j in range(seq.count(chat.prior.NUM)))
            correct = sum(slot < len(decision.links) and decision.links[slot] == owner
                          for slot, owner in links.items())
            stats["correct_links"] += correct
            stats["both_links"] += correct == 2
            stats["both_and_allocate"] += correct == 2 and decision == chat.prior.Decision("allocate", expected)
        elif kinds[i] in PEOPLE:
            stats["role"] += decision == chat.prior.Decision("ask_"+kinds[i])
    stats.update(distinct=len(distinct), unknown_types=len(unknown), unseen_types=len(unseen))
    return dict(counts=stats, rows=details)


def run():
    histories = cap.schedules()["blind"]
    keys, pairs = grade.labels(histories)
    groups = [g for pair in pairs for g in pair]
    if (len(pairs) != 6 or any(len(pair) != 2 for pair in pairs)
            or sorted(i for g in groups for i in g.values()) != list(range(60))
            or any(set(g) != {*PEOPLE, "whole", "edit", "missing"} for g in groups)):
        raise ValueError("Expected six complete reversals")
    indices = sorted(g["user"] for g in groups)
    kinds = {i: kind for g in groups for kind, i in g.items()}
    vocab, cases, control, source = clause_fit.material()
    training = dict(previous=cases[:len(cases)-source["added"]], repeat=control,
                    ordered=cases, blind=cases)
    policies = cap.policies()
    methods = {}
    for name in METHODS:
        policy = policies[name]
        session = chat.factory(policy)
        session._load()
        session.problems._models()
        session.reply(capture.suite.QUESTION)
        ordinary = [replay(session, lines) for lines in histories]
        supplied = [replay(session, lines, grade.opening(lines, key))
                    for lines, key in zip(histories, keys, strict=True)]
        for before, after in zip(ordinary, supplied, strict=True):
            if before[0]["path"].get("plan") in (None, after[0]["path"].get("plan")) and before != after:
                raise ValueError("Changed history without a changed opening vote")
        panel = policy.panel
        view = "blind" if name == "blind" else "ordered"
        if name != "previous" and any(m.vocab != vocab for m in panel.models):
            raise ValueError("Different action vocabulary")
        methods[name] = dict(
            ordinary=summarize(ordinary, histories, keys, pairs),
            supplied=summarize(supplied, histories, keys, pairs),
            assignment=probe(panel, histories, keys, kinds, indices, 1, training[name], view),
            final=probe(panel, histories, keys, kinds, range(60), 2, training[name], view))
    ordered = methods["ordered"]
    stored = ordered["supplied"]["prefixes"]["stored_both"]
    counts = ordered["assignment"]["counts"]
    predictions = dict(stores_four=stored >= 4,
                       beats_masked=stored > methods["blind"]["supplied"]["prefixes"]["stored_both"],
                       direct_majority=ordered["final"]["counts"]["role"] > 12,
                       incomplete=ordered["supplied"]["personal"]["exact"] < 24,
                       unknown=counts["unknown"] > 0, no_echo=counts["encoding_match"] == 0)
    return dict(diagnostic=True, inputs=fit.digest(histories), training=source,
                methods=methods, predictions_met=predictions)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (clause_fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(), sort_keys=True, allow_nan=False, indent=2))
