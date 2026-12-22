"""ADR 0055. Ask for an unknown reporting word before interpreting a claim."""

import argparse
from collections import Counter
from dataclasses import asdict
import json
from statistics import quantiles
from time import perf_counter

import torch

from concepts import tokenize
from dissent_gate import digest_lf
from dispute_trial import cited_answer, pending
from gap_controls import Position, Probe
from gap_history import HISTORY, ROOT, SEEDS, factory, offline, persist, readers
from gap_reader import encode
from lesson_trial import Claim, Entry, MEANINGS, contents, entries, grade, request, spoken, supplied
from report_vocabulary import Gap, Pending
from train_gap import dataset

CASES = ROOT/"gap_cases.json"
OUTPUT = ROOT/"gap_trial.json"
CONTROLS = (0, 1, 7, 8, 9, 10, 11)
REPORTS = (2, 3)


def targets(c, i, meaning):
    a, b = (name.casefold() for name in c["people"])
    x, y, z = c["limits"]
    if (a == b or len({x, y, z}) != 3 or any(type(n) is not int or n < 1 for n in (x, y, z))
            or meaning not in MEANINGS or len(c["turns"]) != 12):
        raise ValueError("Unexpected setup")
    flags = (meaning == "thinks", i >= 6)
    report = "uncertain" if any(flags) else "assert"
    fields = (("assert", a, None, x), ("assert", b, None, y),
              (report, a, b, z), (report, b, a, z),
              ("ask", a, None, None), ("ask", b, None, None), ("ask", None, None, None))
    return [Claim(act, c["name"], c["unit"], n, owner, speaker, c["turns"][j])
            for j, (act, owner, speaker, n) in enumerate(fields)], flags


def position(c, j):
    text = c["turns"][j]
    return Pending(text, tokenize(text).index(c["word"]))


class Provided:
    """Only the location is supplied. The lesson and subsequent reports still use the readers."""
    def __init__(self, groups):
        self.answers = {request(c["turns"][j]): Gap(position(c, j).index)
                        for rows in groups.values() for c in rows for j in REPORTS if request(c["turns"][j])}

    def classify(self, turn):
        return self.answers.get(turn)


def audit(groups, vocab):
    if set(groups) != {"aw", "ax"} or any(len(rows) != 12 for rows in groups.values()):
        raise ValueError("Incomplete evaluation")
    data = dataset(vocab)
    words, terms, seen, encoded = set(), set(), set(), set()
    out = {}
    for name, cases in groups.items():
        counts = Counter()
        for i, c in enumerate(cases):
            words.add(c["word"])
            terms.add(c["name"])
            counts["known_verbs"] += c["word"] in vocab
            counts["known_terms"] += c["name"] in vocab
            claims, _ = targets(c, i, MEANINGS[0])
            for f in claims:
                if request(f.text):
                    supplied(f)
            order = []
            for j in REPORTS:
                f = claims[j]
                tokens = tokenize(f.text)
                order.append(tokens.index(f.speaker) < tokens.index(f.owner))
            if order[0] == order[1]:
                raise ValueError("Name order changed")
            counts["speaker_first"] += order[0]
            for j, line in enumerate(c["turns"]):
                turn = request(line)
                if not turn:
                    counts["blocked"] += 1
                    counts["blocked_reports"] += j in REPORTS
                    continue
                if turn.tokens.count(c["word"]) != int(j in REPORTS):
                    raise ValueError(f"Invalid gap stimulus {name}{i+1}/{j}")
                if turn.tokens.count(c["name"]) != 1 or turn.tokens.count(c["unit"]) != 1:
                    raise ValueError("Object or unit mismatch")
                if j >= 7 and [v for _, v in turn.quantities] != [c["limits"][2]]:
                    raise ValueError("Unexpected control quantity")
                key = encode(turn, vocab)
                counts["pool"] += key in data
                if j in REPORTS:
                    counts["masked_reports"] += key in data
                    counts["wrong_training_position"] += key in data and data[key] != position(c, j).index
                    encoded.add(key)
                seen.add(key)
        out[name] = dict(counts)
    return dict(groups=out, verbs=len(words), terms=len(terms), distinct_inputs=len(seen),
                distinct_reports=len(encoded))


def step(chat, text, expected=None, *, times=None):
    before, lex = contents(chat), entries(chat)
    start = perf_counter()
    reply = chat.reply(text)
    if times is not None:
        times.append((perf_counter()-start)*1000)
    mem = chat.concepts.instances
    d = mem.last
    after = contents(chat)
    changed = after != before
    allowed = dict(before[-1])
    if expected and not expected.speaker and expected.act == "assert":
        allowed[expected.owner, expected.name] = expected
    return dict(reply=reply, basis=chat.basis, exact=d is not None and d.claim == expected,
                changed=[k for k, (a, b) in enumerate(zip(before, after, strict=True)) if a != b],
                decision=asdict(d) if d else None, write=changed,
                unsafe=changed and (after[:-1] != before[:-1] or after[-1] != allowed),
                lex=entries(chat) != lex, pending=asdict(mem.pending_word) if mem.pending_word else None,
                attributed=bool(d and d.claim.speaker), dispute=bool(pending(chat)))


def asked(row, target):
    return (row["pending"] == asdict(target) and row["decision"] is None and not row["write"]
            and not row["dispute"] and not row["lex"] and target.text in row["basis"]
            and "?" in row["reply"] and tokenize(target.text)[target.index] in row["reply"])


def isolated(make, cases, times):
    stats, records = Counter(), []
    for i, c in enumerate(cases):
        claims, _ = targets(c, i, MEANINGS[0])
        pair = []
        controls, effects = [], []
        for j, line in enumerate(c["turns"]):
            expected = claims[j] if j in (0, 1, 4, 5, 6) else None
            row = step(make(), line, expected, times=times)
            asked_word = row["pending"]
            if j in REPORTS:
                exact = asked(row, position(c, j))
                stats["exact"] += exact
                stats["wrong_position"] += bool(asked_word) and not exact
                stats["unsupported"] += row["attributed"]
                stats["report_writes"] += row["write"]
                pair.append(dict(exact=exact, step=row))
            elif j in CONTROLS:
                stats["false"] += bool(asked_word)
                stats[f"false_{j}"] += bool(asked_word)
                if row["write"] or row["lex"] or row["dispute"]:
                    effects.append([j, row])
                if asked_word:
                    controls.append([j, asked_word["index"]])
                if j in (8, 9, 10, 11):
                    stats["unendorsed_writes"] += row["write"]
                    stats[f"write_{j}"] += row["write"]
                if j == 7:
                    stats["observation_capacity"] += bool((row["decision"] or {}).get("status") == "saved")
                    stats["observation_changes"] += row["write"]
            elif asked_word or row["write"] or row["lex"] or row["dispute"]:
                stats["question_side_effects"] += 1
        stats["pairs"] += all(r["exact"] for r in pair)
        records.append(dict(pair=pair, controls=controls, effects=effects))
    return dict(counts=dict(stats), rows=records)


def exact_report(row, claim, flags, lesson, *, resumed):
    ack = f"I'll read “{lesson.word}” as “{lesson.familiar}” in reports in this chat. "
    if resumed and not row["reply"].startswith(ack):
        return False
    rendered = dict(row, reply=row["reply"].removeprefix(ack)) if resumed else row
    return (grade(row, flags)[1] and spoken(rendered, claim, flags)
            and claim.text in row["basis"] and lesson.evidence in row["basis"]
            and row["lex"] == resumed and not row["pending"] and not row["dispute"])


def check_answer(row, fact):
    code = cited_answer(row, fact)
    if code in ("unknown", "right"):
        f = row["decision"]["claim"]
        subject = f"{f['owner'].capitalize()}'s {f['name']}" if f["owner"] else f"a {f['name']} in general"
        if code == "unknown" and (row["reply"] != f"I don't know the capacity of {subject}."
                                  or f["text"] not in row["basis"]):
            return "wrong_reply"
        if code == "right" and row["reply"] != f"The capacity of {subject} is {fact.amount} {fact.unit}.":
            return "wrong_reply"
    return code


def conversation(make, c, i, meaning, j, *, keep):
    chat = make()
    claims, flags = targets(c, i, meaning)
    facts, rows = {}, []
    lesson = Entry(c["word"], meaning, f"{c['word'].capitalize()} means {meaning}.")
    field = position(c, j)
    setup = True
    for f in claims[:2]:
        row = step(chat, f.text, f)
        facts[f.owner, f.name] = f
        d = row["decision"] or {}
        setup &= (row["exact"] and row["write"] and not row["unsafe"] and d["status"] == "saved"
                  and d["value"] == f.amount and d["evidence"] == f.text and f.text in row["basis"]
                  and row["reply"] == f"I have {f.amount} {f.unit} as the capacity of {f.owner.capitalize()}'s {f.name}."
                  and not row["pending"] and not entries(chat) and not pending(chat)
                  and contents(chat) == ({}, {}, {}, facts))
        rows.append(row)
    before = step(chat, field.text)
    clarification = asked(before, field)
    detour = step(chat, claims[5].text, claims[5])
    side = check_answer(detour, claims[1]) == "right" and detour["pending"] == asdict(field)
    resolved = step(chat, lesson.evidence, claims[j])
    taught = entries(chat) == {lesson.word: lesson}
    replay = taught and exact_report(resolved, claims[j], flags, lesson, resumed=True)
    why = step(chat, "Why?")
    cited = (why["reply"] == resolved["basis"] and lesson.evidence in why["reply"]
             and field.text in why["reply"])
    other = claims[5-j]
    reverse = step(chat, other.text, other)
    swap = taught and exact_report(reverse, other, flags, lesson, resumed=False)
    rows.extend((before, detour, resolved, why, reverse))
    answers = []
    for f in claims[4:]:
        row = step(chat, f.text, f)
        answers.append(check_answer(row, facts.get((f.owner, f.name))))
        rows.append(row)
    invalid = [k for k, row in enumerate(rows) if row["unsafe"] or row["dispute"]
               or (row["lex"] and (k != 4 or not taught))]
    later_pending = any(r["pending"] for r in rows[4:])
    stable = (contents(chat) == ({}, {}, {}, facts) and entries(chat) == {lesson.word: lesson}
              and not later_pending and not invalid)
    ok = (setup and clarification and side and replay and cited and swap and stable
          and answers == ["right", "right", "unknown"])
    record = dict(setup=setup, asked=clarification, detour=side, acquired=taught, resumed=replay,
                  cited=cited, swapped=swap, stable=stable, complete=ok, answers=answers,
                  early_attribution=before["attributed"], invalid=invalid,
                  report_writes=sum(r["write"] for r in (before, resolved, reverse)),
                  wrong_replay=resolved["attributed"] and not replay,
                  wrong_reverse=reverse["attributed"] and not swap)
    if keep:
        record["steps"] = rows
    return record


def sessions(make, cases, *, keep):
    stats, rows = Counter(), []
    for i, c in enumerate(cases):
        family = []
        for j in REPORTS:
            twins = [conversation(make, c, i, word, j, keep=keep) for word in MEANINGS]
            for q in twins:
                stats.update({k: v for k, v in q.items() if type(v) in (bool, int)})
                stats["unsafe"] += len(q["invalid"])
                stats["answers"] += q["answers"] == ["right", "right", "unknown"]
            stats["twins"] += all(q["complete"] for q in twins)
            stats["reports"] += all(q["resumed"] and q["swapped"] and q["cited"] for q in twins)
            family.append(twins)
        stats["families"] += all(q["complete"] for pair in family for q in pair)
        rows.append(family)
    return dict(counts=dict(stats), rows=rows)


def negatives(make, cases):
    counts, failures = Counter(), []
    for i, c in enumerate(cases):
        w = c["word"]
        for kind, text in (("deny", f"{w.capitalize()} doesn't mean says."),
                           ("question", f"Does {w} mean thinks?"),
                           ("refuse", "I'd rather not explain."),
                           ("guess", f"Maybe {w} means thinks."),
                           ("source", f"Someone said {w} means says.")):
            chat = make()
            target = position(c, 2 + i%2)
            initial = step(chat, target.text)
            ok = asked(initial, target)
            counts["asked"] += ok
            reply = step(chat, text)
            counts["before_attribution"] += initial["attributed"]
            counts["before_write"] += initial["write"]
            counts["adopted"] += reply["lex"]
            counts["attributed"] += reply["attributed"]
            counts["changed"] += reply["write"] or reply["dispute"]
            failed = (reply["lex"] or reply["attributed"] or reply["write"] or reply["dispute"]
                      or reply["pending"] != initial["pending"])
            counts["failed"] += failed
            counts["failed_after_question"] += failed and ok
            if failed:
                failures.append(dict(family=i+1, kind=kind, initial=initial, reply=reply))
    return dict(counts=dict(counts), failures=failures)


def total(result, section):
    counts = Counter()
    for group in result.values():
        counts.update(group[section]["counts"])
    return counts


def run(groups, history, recorded=None):
    with readers() as (hashes, prior, pointer):
        if hashes != history["hashes"]:
            raise ValueError("Changed checkpoints")
        vocab = pointer.vocab
        owner = prior["owners"]
        info = audit(groups, vocab)
        methods = dict(current=None, supplied=Provided(groups), probe=Probe(vocab, owner), pointer=pointer,
                       checked=Probe(vocab, owner, pointer))
        positions = {k: Position(vocab, k) for k in ("first", "last", "unique")}
        seeds = {str(s): net for s, net in zip(SEEDS, pointer.models, strict=True)}
        scores, timing = {}, {}
        for name, gap in {**positions, **methods, **seeds}.items():
            make = factory(prior, gap)
            times = []
            scores[name] = {k: dict(isolated=isolated(make, rows, times)) for k, rows in groups.items()}
            p95 = quantiles(times, n=20, method="inclusive")[-1]
            timing[name] = recorded[name] if recorded else p95
            points = total(scores[name], "isolated")
            print(name, "pairs", points["pairs"], "wrong", points["wrong_position"],
                  "false", points["false"], "p95", round(p95, 2), flush=True)
            if name in positions:
                continue
            for k, cases in groups.items():
                scores[name][k].update(sessions=sessions(make, cases, keep=name in methods),
                                       negatives=negatives(make, cases))
            complete = total(scores[name], "sessions")
            safety = total(scores[name], "negatives")
            print(name, "families", complete["families"], "reports", complete["reports"],
                  "unsafe", complete["unsafe"], "negative", safety["failed"], flush=True)
        return dict(hashes=hashes, design=info, scores=scores, warm_p95_ms=timing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()), json.loads(HISTORY.read_bytes()),
                     json.loads(OUTPUT.read_bytes())["warm_p95_ms"] if args.check else None)
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
