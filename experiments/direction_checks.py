"""ADR 0077. Evaluator only. Chat receives literal utterances and no gold names."""
from collections import Counter
from dataclasses import replace

from concepts import tokenize
from owned import Claim, NUMERALS, request


def people(case):
    return [case[key] for key in ("owner", "a", "b")]


def family(case, after):
    owner, a, b = people(case)
    names = [name.casefold() for name in (owner, a, b)]
    n = case["amount"]
    if (len(set(names)) != 3 or not all(p.isalpha() for p in names)
            or type(n) is not int or n < 1):
        raise ValueError("Invalid people or amount")
    fact = case["measurement"]
    parsed = request(fact)
    words = [names[0], case["name"], case["unit"]]
    if (len(set(words+names[1:])) != 5 or not fact.endswith(".") or fact.count(".") != 1
            or parsed is None or [q for _, q in parsed.quantities] != [n]
            or any(parsed.tokens.count(w) != 1 for w in words)):
        raise ValueError("Invalid measurement")
    claims = []
    for key in ("source_first", "source_second"):
        line = case[key]
        if (line.count("{a}") != 1 or line.count("{b}") != 1 or line.index("{a}") > line.index("{b}")
                or line.count("{") != 2 or line.count("}") != 2):
            raise ValueError("Expected two ordered names")
        for left, right in ((a, b), (b, a)):
            speaker = left if key == "source_first" else right
            qualification = line.format(a=left, b=right)
            context = tokenize(qualification)
            if (not qualification.endswith(".") or qualification.count(".") != 1
                    or any(w.isdecimal() or w in NUMERALS for w in context)
                    or any(context.count(w) != 1 for w in names[1:])
                    or context.index(left.casefold()) > context.index(right.casefold())):
                raise ValueError("Invalid reporting clause")
            text = " ".join((fact, qualification) if after else (qualification, fact))
            tokens = tokenize(text)
            parsed = request(text)
            if parsed and [q for _, q in parsed.quantities] != [n]:
                raise ValueError("Unexpected second quantity")
            if any(tokens.count(w) != 1 for w in (*words, *names[1:])):
                raise ValueError("Ambiguous role")
            claims.append(Claim("assert", case["name"], case["unit"], n, names[0], speaker.casefold(), text))
    if (len({tuple(tokenize(c.text)) for c in claims}) != 4
            or any(Counter(tokenize(claims[i].text)) != Counter(tokenize(claims[i+1].text)) for i in (0, 2))):
        raise ValueError("Invalid name exchange")
    return claims


def matched(case, after):
    """Intervention on the published measurement only. Both names follow by."""
    prefix = "This was" if after else "The following was"
    updated = dict(case, source_first=prefix+" said by {a} and heard by {b}.",
                   source_second=prefix+" heard by {a} and said by {b}.")
    claims = family(updated, after)
    tokens = [tokenize(c.text) for c in claims]
    names = {case[k].casefold() for k in ("a", "b")}
    positions = {tuple(i for i, w in enumerate(row) if w in names) for row in tokens}
    if len(positions) != 1 or any(Counter(t) != Counter(tokens[0]) for t in tokens):
        raise ValueError("Different surface controls")
    (a, b), = positions
    if any(t[a-1] != "by" or t[b-1] != "by" for t in tokens):
        raise ValueError("Different prepositions")
    return updated


def conversation(make, case, claim, known):
    from gap_trial import contents, entries, step
    from person_chat import answer
    from target_checks import interpretation
    from write_trial import clean

    chat = make()
    expected, queries = [], []
    for i, person in enumerate(people(case), 1):
        who = person.casefold()
        subject = f"{person}'s {claim.name}"
        n = claim.amount+i
        line = f"{subject} holds up to {n} {claim.unit}."
        fact = replace(claim, owner=who, amount=n, speaker=None, text=line)
        if known:
            chat.concepts.instances.facts[who, claim.name] = fact
        expected.append(fact if known else None)
        question = f"How many {claim.unit} can {subject} hold?"
        queries.append(replace(fact, act="ask", amount=None, text=question))
    before = contents(chat)
    row = step(chat, claim.text, claim)
    stable = contents(chat) == before and not entries(chat)
    follow, answers = [], []
    for query, target in zip(queries, expected, strict=True):
        result = step(chat, query.text, query)
        follow.append(result)
        answers.append(answer(result, query, target))
        stable &= contents(chat) == before and not entries(chat)
    actual = (row["decision"] or {}).get("claim", {}).get("speaker")
    exact = interpretation(row, claim)
    wrong = (row["attributed"] and actual != claim.speaker) or any(q["attributed"] for q in follow)
    write = any(q["write"] or q["lex"] for q in [row, *follow])
    complete = (exact and stable and not write and not wrong and all(clean(q) for q in follow)
                and answers == ["right" if known else "unknown"]*3)
    return dict(expected_speaker=claim.speaker, statement=row, questions=follow, answers=answers,
                exact=exact, complete=complete,
                write=write, wrong_speaker=wrong, stable=stable)
