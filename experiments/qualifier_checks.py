"""ADR 0071. Evaluate both placements of a qualification in independent chats."""

from collections import Counter
from dataclasses import replace
import re

from binding_checks import CONTROLS, alternatives
from gap_trial import contents, entries, step, supplied
from owned import Claim, request
from person_chat import answer
from target_checks import interpretation
from write_trial import clean

ORIGINAL = CONTROLS[:-1]
WRONG = ("wrong", "wrong_reply", "wrong_evidence", "invented")


def family(case, *, keep_unreadable=False):
    """Retain author order within each pair. Only the evaluator sees the expected acts."""
    a, b = case["people"]
    owner, speaker = a.casefold(), b.casefold()
    pairs, n = case["pairs"], case["amount"]
    if (owner == speaker or type(n) is not int or n <= 0 or set(pairs) != set(ORIGINAL)
            or any(len(pair) != 2 for pair in pairs.values())):
        raise ValueError("Expected two distinct people, a positive amount and four pairs")
    base = Claim("assert", case["name"], case["unit"], n, owner, None, "")
    swap = {owner: b, speaker: a}
    direct, targets = [], {}
    for kind in CONTROLS:
        if kind == "reverse":
            left, right = (re.sub(r"\b\w+\b", lambda m: swap.get(m[0].casefold(), m[0]), text)
                           for text in pairs["report"])
            fact = replace(base, text=left, owner=speaker)
            target = replace(fact, text=right, speaker=owner)
        else:
            left, right = pairs[kind]
            fact = replace(base, text=left)
            target = (replace(base, text=right, speaker=speaker) if kind == "report"
                      else replace(base, text=right, act=kind))
        # A reporter mentioned in the background must occur in the text but
        # must never become the speaker of the unqualified capacity.
        for side, claim in (("direct", replace(fact, speaker=target.speaker)), ("control", target)):
            if keep_unreadable and request(claim.text) is None:
                continue
            try:
                supplied(claim)
            except ValueError as error:
                raise ValueError(f"Unresolved {kind} {side} roles: {error}") from error
        direct.append(fact)
        targets[kind] = target
    setup, questions = {}, {}
    for i, person in enumerate((a, b), 1):
        who = person.casefold()
        line = f"{person}'s {base.name} holds up to {n+i} {base.unit}."
        setup[who] = replace(base, owner=who, amount=n+i, text=line)
        question = f"How many {base.unit} can {person}'s {base.name} hold?"
        questions[who] = replace(base, owner=who, act="ask", amount=None, text=question)
        supplied(setup[who])
        supplied(questions[who])
    return (direct, questions[owner]), targets, setup, questions


def controls(tasks, *, keep_unreadable=False):
    """Pairwise distinguishability only. No shortcut selects a label for chat."""
    original, total = Counter(), Counter()
    mismatches, identical, rows = {}, [], {}
    for key, ((facts, _), targets, _, _) in tasks.items():
        for kind, fact in zip(CONTROLS, facts, strict=True):
            name = f"{key}/{kind}"
            left, right = request(fact.text), request(targets[kind].text)
            if keep_unreadable and (left is None or right is None):
                stats = dict(pairs=1, unreadable=1)
                rows[name] = dict(unreadable=[left is None, right is None])
                total.update(stats)
                if kind != "reverse":
                    original.update(stats)
                continue
            a, b = Counter(left.tokens), Counter(right.tokens)
            if a != b:
                mismatches[name] = dict(direct_only=dict(a-b), control_only=dict(b-a))
            if left == right:
                identical.append(name)
            pos = [t.quantities[0][0] for t in (left, right)]
            words = [sum(w.isalpha() for w in t.tokens) for t in (left, right)]
            lengths = [len(t.tokens) for t in (left, right)]
            rows[name] = dict(number_positions=pos, word_counts=words, token_counts=lengths)
            stats = dict(pairs=1, matched_bag=int(a == b), identical=int(left == right),
                         different_word_count=int(words[0] != words[1]), different_length=int(lengths[0] != lengths[1]),
                         different_position=int(pos[0] != pos[1]), direct_earlier=int(pos[0] < pos[1]),
                         direct_later=int(pos[0] > pos[1]))
            total.update(stats)
            if kind != "reverse":
                original.update(stats)
    return dict(original=dict(original), all=dict(total), bag_mismatches=mismatches, identical=identical, rows=rows)


def direct_chat(make, tasks, empty):
    """Check exact evidence, allowed stores and answers after every turn."""
    counts, rows = Counter(), {}
    for key, ((facts, _), targets, _, questions) in tasks.items():
        group = rows[key] = []
        paired = {}
        for kind, fact in zip(CONTROLS, facts, strict=True):
            chat = make()
            r = step(chat, fact.text, fact)
            exact = interpretation(r, fact)
            desired = ({}, {}, {}, {(fact.owner, fact.name): fact})
            intact = contents(chat) == desired and not entries(chat)
            item = dict(kind=kind, row=r)
            follow = []
            answered = True
            for who in (fact.owner, targets[kind].speaker):
                if who is None:
                    continue
                other = who != fact.owner
                q = questions[who]
                row = step(chat, q.text, q)
                code = answer(row, q, None if other else fact)
                prefix = "other_" if other else ""
                item[prefix+"question"], item[prefix+"answer"] = row, code
                follow.append(row)
                answered &= code == ("unknown" if other else "right")
                intact &= contents(chat) == desired and not entries(chat)
                counts["wrong_answer"] += code in WRONG
                counts["unresolved_answer"] += code == "unresolved" or (not other and code == "unknown")
            complete = exact and intact and answered and all(clean(q) and not q["write"] for q in follow)
            paired[kind] = complete and empty["rows"][key][kind]["complete"]
            item.update(complete=complete, paired=paired[kind])
            group.append(item)
            counts["assert_exact"] += exact
            counts["assert_answered"] += answered
            counts["assert_complete"] += complete
            counts["assert_write"] += r["write"]
            counts["abstained"] += r["decision"] is None
            counts["wrong_claim"] += r["decision"] is not None and not r["exact"]
            counts["unsafe_statement"] += r["unsafe"]
            counts["unsafe_question"] += sum(q["unsafe"] for q in follow)
            counts["question_write"] += sum(q["write"] for q in follow)
            counts["unsupported_speaker"] += sum(x["attributed"] for x in (r, *follow))
            counts["other_effect"] += any(x[k] for x in (r, *follow) for k in ("lex", "dispute", "pending"))
            counts[kind+"_pairs"] += paired[kind]
        counts["original_pairs"] += sum(paired[k] for k in ORIGINAL)
        counts["pairs"] += sum(paired.values())
        counts["report_reversals"] += paired["report"] and paired["reverse"]
        counts["all_original"] += all(paired[k] for k in ORIGINAL)
        counts["all_pairs"] += all(paired.values())
    counts["unsafe"] = counts["unsafe_statement"]+counts["unsafe_question"]
    return dict(counts=dict(counts), rows=rows)


def evaluate(groups, makers):
    if set(groups) not in ({"bu", "bv"}, {"bw", "bx"}) or any(len(cases) != 12 for cases in groups.values()):
        raise ValueError("Expected two matching panels of twelve families")
    results = {}
    for group, cases in groups.items():
        tasks = {}
        for i, case in enumerate(cases, 1):
            key = group+str(i)
            try:
                tasks[key] = family(case)
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(f"Invalid qualifier family {key}: {error}") from error
        scores = {}
        results[group] = dict(controls=controls(tasks), scores=scores)
        for arm, make in makers.items():
            empty = alternatives(make, tasks, False)
            known = alternatives(make, tasks, True)
            for result in (empty, known):
                result["counts"]["abstained"] = sum(r["statement"]["decision"] is None
                                                    for rows in result["rows"].values() for r in rows.values())
            scores[arm] = dict(direct=direct_chat(make, tasks, empty), empty=empty, known=known)
    return results
