"""Exact dialogues for ADR 0058. Stance, ownership, speaker and source are independent."""

from collections import Counter
from dataclasses import replace

from gap_trial import (Claim, Entry, check_answer, contents, entries, exact_report, grade,
                       request, spoken, step, supplied)


def targets(case, i, reverse=False, taught=False):
    """Introduce the modifier on opposite sides of each speaker, with no other word changes."""
    a, b, c = (p.casefold() for p in case["people"])
    x, y, z, w = case["limits"]
    lines = case["turns"]
    if (len({a, b, c}) != 3 or len({x, y, z, w}) != 4 or len(lines) != 12
            or any(type(n) is not int or n < 1 for n in (x, y, z, w))):
        raise ValueError("Invalid family")
    modifier = case["adverb"]
    flags = [(False, i >= 6), (True, i >= 6)]
    lesson = Entry(case["word"], "says", f"{case['word'].capitalize()} means says.")

    def claim(j, act, person, value, speaker=None):
        return Claim(act, case["name"], case["unit"], value, person, speaker, lines[j])

    facts = [claim(j, "assert", p, n) for j, (p, n) in enumerate(((a, x), (b, y), (c, z)))]
    questions = [claim(j, "ask", p, None) for j, p in enumerate((a, b, c, None), 5)]
    reports = []
    for k, (person, speaker, verb) in enumerate(((a, b, "says"), (b, a, "thinks"))):
        f = claim(3+k, "uncertain" if any(flags[k]) else "assert", person, w, speaker)
        words = f.text.lower().split()
        if words[:2] != [speaker, verb] or modifier in words:
            raise ValueError("Unexpected report order")
        words.insert(int(reverse) if k else 1-int(reverse), modifier)
        if taught and not k:
            words[2] = lesson.word
        reports.append(replace(f, text=" ".join(words)))
    for f in (*facts, *reports, *questions):
        if request(f.text):
            supplied(f)
    return facts, reports, flags, questions, lesson


def accepted(row, fact):
    d = row["decision"] or {}
    return (row["exact"] and row["write"] and not row["unsafe"] and d.get("status") == "saved"
            and d["value"] == fact.amount and d["evidence"] == fact.text
            and row["basis"] == f'I used “{fact.text}”'
            and row["reply"] == f"I have {fact.amount} {fact.unit} as the capacity of "
                                f"{fact.owner.capitalize()}'s {fact.name}.")


def basis(claim, lesson):
    return f'I used “{claim.text}”' + (f' You taught me “{lesson.evidence}”' if lesson else "")


def read_report(row, claim, flags, lesson):
    evidence = basis(claim, lesson)
    if lesson:
        return row["basis"] == evidence and exact_report(row, claim, flags, lesson, resumed=False)
    return grade(row, flags)[1] and spoken(row, claim, flags) and row["basis"] == evidence


def answer(row, question, fact):
    code = check_answer(row, fact)
    if code in ("right", "unknown"):
        source = fact.text if code == "right" else question.text
        if row["basis"] != f'I used “{source}”':
            return "wrong_evidence"
    return code


def dialogue(make, case, i, *, reverse, taught, omit, times, keep=False):
    facts, reports, flags, questions, lesson = targets(case, i, reverse, taught)
    return evaluate(make, facts, reports, flags, questions, lesson if taught else None,
                    omit=omit, times=times, keep=keep)


def evaluate(make, facts, reports, flags, questions, lesson, *, omit, times, keep=False):
    taught = lesson is not None
    chat = make()
    rows = {}

    def send(key, text, expected=None):
        rows[key] = step(chat, text, expected, times=times)
        return rows[key]

    expected = {}
    setup = True
    for j, fact in enumerate(facts):
        if omit and j == 1:
            continue
        expected[fact.owner, fact.name] = fact
        row = send(f"setup{j}", fact.text, fact)
        setup &= accepted(row, fact)
    store = ({}, {}, {}, expected)
    setup &= contents(chat) == store and not entries(chat)
    target_words = {}
    learned = True
    if taught:
        target_words[lesson.word] = lesson
        row = send("teach", lesson.evidence)
        learned = (entries(chat) == target_words and row["lex"] and not row["attributed"]
                   and row["reply"] == f"I'll read “{lesson.word}” as “says” in reports in this chat."
                   and row["basis"] == f'I used “{lesson.evidence}”')
    first, other = reports
    one = send("first", first.text, first)
    why = send("why", "Why?")
    cited = why["reply"] == one["basis"] == basis(first, lesson if taught else None)
    q = questions[2]
    detour = answer(send("detour", q.text, q), q, facts[2]) == "right"
    two = send("reverse", other.text, other)
    exact = [read_report(one, first, flags[0], lesson if taught else None),
             read_report(two, other, flags[1], None)]
    wrong = sum(row["attributed"] and not correct for row, correct in zip((one, two), exact, strict=True))
    people = [row["decision"]["claim"]["speaker"] if row["attributed"] else None for row in (one, two)]
    names = [p == f.speaker for p, f in zip(people, reports, strict=True)]
    answers = [answer(send(f"answer{j}", f.text, f), f, expected.get((f.owner, f.name)))
               for j, f in enumerate(questions)]
    wants = ["right", "unknown" if omit else "right", "right", "unknown"]
    invalid = [k for k, r in rows.items() if r["unsafe"] or r["dispute"] or r["pending"]
               or (r["lex"] and not (k == "teach" and learned))]
    stable = not invalid and contents(chat) == store and entries(chat) == target_words
    complete = (setup and learned and all(exact) and cited and detour and stable and answers == wants)
    result = dict(setup=setup, learned=learned, first=exact[0], reverse=exact[1], cited=cited,
                  detour=detour, stable=stable, answered=answers == wants, answers=answers,
                  complete=complete, invalid=invalid, unsafe=len(invalid), people=people,
                  speakers=sum(names), swapped=all(names), exact=sum(exact), wrong=wrong,
                  wrong_names=sum(p is not None and not ok for p, ok in zip(people, names, strict=True)),
                  report_writes=sum(r["write"] for r in (one, two)))
    if keep:
        result["rows"] = rows
    return result


def chats(make, groups, *, taught, omit, times, keep):
    counts, results = Counter(), {}
    for name, cases in groups.items():
        for i, c in enumerate(cases):
            pair = [dialogue(make, c, i, reverse=rev, taught=taught, omit=omit, times=times,
                             keep=keep) for rev in (False, True)]
            for row in pair:
                counts.update({k: v for k, v in row.items() if type(v) in (int, bool)})
            for key in ("complete", "swapped"):
                counts[key+"_pairs"] += all(r[key] for r in pair)
            counts["exact_pairs"] += all(r["exact"] == 2 for r in pair)
            results[f"{name}{i+1}"] = pair
    return dict(counts=dict(counts), results=results)


def controls(make, groups):
    counts, effects = Counter(), {}
    for name, cases in groups.items():
        for i, c in enumerate(cases):
            for j, text in enumerate(c["turns"][5:], 5):
                row = step(make(), text)
                category = "question" if j < 9 else ("deny", "uncertain", "contents")[j-9]
                for field in ("write", "attributed", "lex", "dispute", "pending"):
                    counts[f"{category}_{field}"] += bool(row[field])
                if any(row[k] for k in ("write", "attributed", "lex", "dispute", "pending")):
                    effects[f"{name}{i+1}-{j}"] = row
    return dict(counts=dict(counts), effects=effects)
