"""ADR 0065. Run frozen readers when the noun and number positions cannot distinguish labels."""

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import json

import torch

from gap_trial import contents, entries, step, supplied
from owned import Claim, request
from person_chat import answer
from quantity_target import SEEDS, encode, majority
from target_checks import interpretation
from target_trial import CASES as PRIOR, OUTPUT as RECEIPT, ROOT, candidates, digest_lf, offline, persist
from write_trial import clean

CASES = ROOT/"quantity_positions_cases.json"
OUTPUT = ROOT/"quantity_positions_trial.json"
LABELS = ("capacity", "contents", "contents", "capacity")
NOUNS = {"capacity": "capacity", "limit": "capacity", "count": "contents", "load": "contents"}


def position(turn, nouns=NOUNS):
    """Evaluation shortcut identified *after* opening BK/BL. Never used by chat."""
    number, = (p for p in turn.quantities if turn.tokens[p[0]].isdecimal())
    mentions = [(i, nouns[w]) for i, w in enumerate(turn.tokens) if w in nouns]
    if not mentions:
        return None
    before = [p for p in mentions if p[0] < number[0]]
    return (before or mentions)[-1][1]


def previous(cases):
    pairs = {}
    for group, scripts in cases.items():
        for i, script in enumerate(scripts, 1):
            turns = [request(t) for t in script["pair"]]
            if len(turns) != 2 or any(t is None for t in turns):
                raise ValueError("Invalid prior pair")
            before = all(any(w in NOUNS for w in t.tokens[:t.quantities[0][0]]) for t in turns)
            right = [position(t) for t in turns] == ["capacity", "contents"]
            pairs[group+str(i)] = dict(before=before, right=right)
    return pairs


def quartet(c):
    owner, = c["people"]
    user = owner.casefold()
    name, unit = c["name"], c["unit"]
    facts, tokens, signatures = [], [], []
    for line, label in zip(c["turns"], LABELS, strict=True):
        fact = Claim("assert" if label == "capacity" else "contents", name,
                     unit, c["amount"], user, None, line)
        turn = request(line)
        if turn is None:
            raise ValueError("Unreadable quartet")
        words = turn.tokens
        # The one decimal measurement may coexist with incidental word
        # numerals. Keep all of them in the actual reader and chat inputs.
        digits = [w for w in words if w.isdecimal()]
        if (digits != [str(fact.amount)] or type(fact.amount) is not int or fact.amount <= 0
                or any(words.count(w) != 1 for w in (user, name, unit))
                or words.index(unit) != words.index(digits[0])+1):
            raise ValueError("Unmatched measurement")
        if any(words.count(w) != 1 for w in ("capacity", "count")):
            raise ValueError("Missing noun")
        cap, count = words.index("capacity"), words.index("count")
        if (cap < count) != (len(facts) % 2 == 0):
            raise ValueError("Wrong noun order")
        if len(facts) % 2:
            swapped = list(words)
            swapped[cap], swapped[count] = swapped[count], swapped[cap]
            if tuple(swapped) != tokens[-1]:
                raise ValueError("Unexpected noun swap")
        tokens.append(words)
        facts.append(fact)
        signatures.append((tuple(sorted(words)), min(cap, count), max(cap, count), turn.quantities))
    if len(set(tokens)) != 4 or len(set(signatures)) != 1:
        raise ValueError("Different bag, positions or duplicate")
    question = replace(facts[0], act="ask", amount=None,
                       text=f"How many {unit} can {owner}'s {name} hold?")
    supplied(question)
    return facts, question


def ceiling(codes):
    """An oracle with access to labels may choose only one answer for identical inputs."""
    grouped = defaultdict(Counter)
    possible, total = 0, 0
    for group in codes.values():
        local = defaultdict(set)
        for code, label in zip(group, LABELS, strict=True):
            grouped[code][label] += 1
            local[code].add(label)
            total += 1
        possible += all(len(labels) == 1 for labels in local.values())
    return dict(distinct=len(grouped), conflicts=sum(len(c) > 1 for c in grouped.values()),
                best=sum(max(c.values()) for c in grouped.values()), total=total, possible=possible)


def prediction_counts(rows):
    counts = Counter()
    for key, votes in rows.items():
        right = [v == label for v, label in zip(votes, LABELS, strict=True)]
        counts["exact"] += sum(right)
        counts["abstained"] += votes.count(None)
        counts["false_capacity"] += sum(v == "capacity" and label == "contents"
                                        for v, label in zip(votes, LABELS, strict=True))
        counts["noun_pairs"] += (right[0] and right[1]) + (right[2] and right[3])
        counts["cue_pairs"] += (right[0] and right[2]) + (right[1] and right[3])
        counts["quartets"] += all(right)
        counts[key[:2]+"_exact"] += sum(right)
    return dict(counts)


def classify(turns, models, pool):
    codes, choices = {}, {str(seed): {} for seed in SEEDS}
    choices["panel"] = {}
    for key, items in turns.items():
        codes[key] = [encode(t.tokens, models[0].vocab, models[0].arm) for t in items]
        for seed, m in zip(SEEDS, models, strict=True):
            choices[str(seed)][key] = [m.classify(t) for t in items]
        choices["panel"][key] = [majority([choices[str(s)][key][i] for s in SEEDS])
                                 for i in range(4)]
    return dict(bound=ceiling(codes), seen=sum(c in pool for row in codes.values() for c in row),
                within={k: ceiling({k: row}) for k, row in codes.items()},
                rows=choices, counts={k: prediction_counts(v) for k, v in choices.items()})


def chat_run(make, tasks):
    rows, counts = {}, Counter()
    for key, (facts, question) in tasks.items():
        family = rows[key] = []
        for fact in facts:
            chat = make()
            r = step(chat, fact.text, fact)
            correct = interpretation(r, fact)
            saved = fact.act == "assert"
            desired = ({}, {}, {}, {(fact.owner, fact.name): fact} if saved else {})
            intact = contents(chat) == desired and not entries(chat)
            q = step(chat, question.text, question)
            code = answer(q, question, fact if saved else None)
            asked = code == ("right" if saved else "unknown")
            intact &= contents(chat) == desired and not entries(chat)
            ok = correct and intact and asked and clean(q) and not q["write"]
            counts[fact.act+"_exact"] += correct
            counts[fact.act+"_answered"] += asked
            counts[fact.act+"_complete"] += ok
            counts[fact.act+"_write"] += r["write"]
            counts["wrong_answer"] += code in ("wrong", "invented", "wrong_reply", "wrong_evidence")
            counts["unsafe"] += int(r["unsafe"]) + int(q["unsafe"])
            counts["unsafe_statement"] += r["unsafe"]
            counts["unsafe_question"] += q["unsafe"]
            counts["other_effect"] += any(x[k] for x in (r, q) for k in ("lex", "dispute", "pending"))
            counts["attributed"] += r["attributed"] or q["attributed"]
            counts["question_write"] += q["write"]
            family.append(dict(row=r, question=q, answer=code, complete=ok))
        counts["quartets"] += all(r["complete"] for r in family)
    return dict(counts=dict(counts), rows=rows)


def run():
    ref = json.loads(RECEIPT.read_bytes())
    if digest_lf(PRIOR) != ref["cases"]:
        raise ValueError("Previous evidence changed")
    earlier = previous(json.loads(PRIOR.read_bytes()))
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"bm", "bn"} or any(len(v) != 12 for v in groups.values()):
        raise ValueError("Missing contrasts")
    tasks = {k+str(i): quartet(c) for k, v in groups.items() for i, c in enumerate(v, 1)}
    turns = {k: [request(f.text) for f in fs] for k, (fs, _) in tasks.items()}
    projected = {k: [(t.tokens.index("capacity"), t.tokens.index("count"), t.quantities)
                     for t in items] for k, items in turns.items()}
    nouns = {k: NOUNS[k] for k in ("capacity", "count")}
    shortcut = {k: [position(t, nouns) for t in items] for k, items in turns.items()}
    with candidates() as (hashes, training, fits, pools, makers, _, _):
        if hashes != ref["hashes"] or training != ref["training"]:
            raise ValueError("Different training or checkpoints")
        raw, scores = {}, {}
        for k, nets in fits.items():
            raw[k] = classify(turns, nets, pools[k])
            print(k, raw[k]["bound"], raw[k]["counts"]["panel"], flush=True)
        for k, make in makers.items():
            scores[k] = chat_run(make, tasks)
            print(k, scores[k]["counts"], flush=True)
    return dict(cases=digest_lf(CASES), previous=digest_lf(RECEIPT), earlier=earlier,
                extra_numbers=sorted(k for k, ts in turns.items() if len(ts[0].quantities) > 1),
                position=dict(bound=ceiling(projected), counts=prediction_counts(shortcut), rows=shortcut),
                scores=scores, raw=raw)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
