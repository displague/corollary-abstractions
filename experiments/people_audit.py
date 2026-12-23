"""Opened diagnostics for ADR 0149. No interventions enter the sealed comparison.

Expect more correct assignments after supplying openings, at least one
missed personal question even with supplied shares, no overlap between
training name spellings and the evaluated roster, and a nearest-name
baseline that misses at least one complete reversal. Compare both the
actual Chat state and direct action votes with the same keyed units.
"""
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from clause_audit import replay, capture
from owner_choice import plain
import people_capture as cap
import people_chat as chat
import people_fit as fit
import people_score as grade
from quantity_literals import parse


def symbolic(lines, key):
    """Give the positional controls a complete name roster but no recipient mask."""
    order = grade.roster(lines, key)
    text = parse(lines[1])
    before = []
    nearest = []
    for position in text.positions:
        options = [i for i, w in enumerate(text.words) if w in order]
        i = min(options, key=lambda j: abs(j-position))
        nearest.append(text.words[i])
        before.append(next((text.words[j] for j in reversed(options) if j < position), None))
    return dict(order=order[:2], nearest=nearest, preceding=before)


def links(lines, key):
    shares = grade.shares(lines, key)
    return tuple(sorted(shares, key=lambda name: shares[name].slot))


def direct(policy, line, key):
    seq, names = fit.anonymize(line, key["source"], key["output"], policy.view)
    addresses = tuple("named:"+w for w in names)
    return seq, names, chat.resolve(policy.panel(seq), addresses)


def probe(policy, histories, keys, pairs, training):
    counts = Counter()
    vocab = policy.panel.models[0].vocab
    seen = {tuple(fit.prior.encode(seq, vocab, "ordered")) for seq, _, _ in training}
    traces = []
    for pair in pairs:
        complete = True
        for part in pair:
            i = part["whole"]
            k, lines = keys[i], histories[i]
            want = links(lines, k)
            seq, names, read = direct(policy, lines[1], k)
            ids = tuple(fit.prior.encode(seq, vocab, "ordered"))
            counts["seen"] += ids in seen
            counts["unknown"] += 1 in ids
            counts["roster"] += set(grade.roster(lines, k)) <= set(names)
            counts["allocate"] += read.action == "allocate"
            success = read == chat.Decision("allocate", want)
            counts["both"] += success
            complete = complete and success
            traces.append(dict(index=i+1, names=names, expected=want, action=asdict(read),
                               unknown=[w for w in seq if w not in vocab]))
            for j in part.values():
                key = keys[j]
                seq, names, read = direct(policy, histories[j][-1], key)
                kind = key["kind"]
                counts["seen_"+kind] += tuple(fit.prior.encode(seq, vocab, "ordered")) in seen
                if kind in ("whole", "edit"):
                    counts[kind] += read.action == ("ask_whole" if kind == "whole" else "pass")
                else:
                    counts[kind] += read.action == "ask_named:"+key["target"]
                    # Exact equality against supplied shares. No learned request vote.
                    matches = set(names) & set(key["shares"])
                    counts["lookup_"+kind] += (matches == {key["target"]} if kind == "person"
                                               else not matches)
        counts["reversals"] += complete
    return dict(counts=counts, assignments=traces)


def run():
    histories = cap.schedules()["blind"]
    keys, pairs = grade.labels(histories)
    vocab, rows, training = fit.material()
    names = {key["target"] for key in keys if key["target"]}
    import people_lessons
    training_names = {k.casefold() for k in people_lessons._NAMES}
    methods, controls = {}, Counter()
    for pair in pairs:
        correct = Counter()
        for part in pair:
            i = part["whole"]
            lines, key = histories[i], keys[i]
            for method, predicted in symbolic(lines, key).items():
                success = tuple("named:"+str(w) for w in predicted) == links(lines, key)
                correct[method] += success
                controls[method] += success
        for method, n in correct.items():
            controls[method+"_reversals"] += n == 2
    policies = cap.policies()
    for name in fit.ARMS:
        policy = policies[name]
        if any(m.vocab != vocab for m in policy.panel.models):
            raise ValueError("Different vocabulary")
        session = chat.factory(policy)
        session._load()
        session.problems._models()
        session.reply(capture.suite.QUESTION)
        supplied = []
        codes = []
        for lines, k in zip(histories, keys, strict=True):
            turns = replay(session, lines, grade.opening(lines, k))
            supplied.append(json.loads(json.dumps(dict(turns=turns))))
            number = grade.prior.legal_score.number(grade.g.public.extract(turns[-1]["reply"]))
            codes.append(grade.query_score.code(number, k))
        methods[name] = dict(supplied=grade.proof(supplied, histories, keys, pairs, codes),
                             direct=probe(policy, histories, keys, pairs, rows[name]))
    return dict(diagnostic=True, inputs=cap.people_reference.INPUT, training=training,
                roster=len(names), name_overlap=sorted(names & training_names),
                vocabulary_overlap=sorted(names & vocab.keys()), controls=controls, methods=methods)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(), sort_keys=True, allow_nan=False, indent=2))
