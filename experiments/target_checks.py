"""ADR 0064. Score independent sentences, seeded chats and isolated controls separately."""

from collections import Counter
from dataclasses import replace
import re

from concepts import tokenize
from edit_checks import ACTIONS, branch, scenario
from gap_trial import step, supplied
from owned import request
from person_chat import accepted, basis, read_report
from quantity_target import SEEDS, encode, majority
from separate_controls import _stance
from write_trial import clean


def cases(groups, fresh):
    """Construct expected claims. Only the original text is visible to Chat."""
    for group, scripts in groups.items():
        for i, case in enumerate(scripts, 1):
            facts = scenario(case)
            if group == "bl":
                facts[4] = replace(facts[4], act="assume")
            edits = {}
            for j, kind in enumerate(ACTIONS, 2):
                key = "assume" if facts[j].act == "assume" else kind
                edits[key] = (facts, kind, facts[j])
            pair = []
            if fresh:
                report = facts[6]
                a, b = report.owner, report.speaker
                names = {p.casefold(): p for p in case["people"]}
                swap = {a: names[b], b: names[a]}
                text = re.sub(r"\b\w+\b", lambda m: swap.get(m[0].casefold(), m[0]), report.text)
                reverse = replace(report, owner=b, speaker=a, text=text)
                if request(text):
                    supplied(reverse)
                edits["reverse"] = ([*facts[:6], reverse, *facts[7:]], "report", reverse)
                for act, line in zip(("assert", "contents"), case["pair"], strict=True):
                    claim = replace(facts[2], text=line, act=act)
                    if request(line):
                        supplied(claim)
                    pair.append(claim)
            yield group+str(i), edits, pair


def raw(groups, nets, pool):
    """Score six-way predictions before proposal, address or state checks."""
    stats, records, inputs = Counter(), {}, {}
    model = nets[0]
    for key, edits, pair in cases(groups, True):
        turns = [(k, target.text, "report" if k == "reverse" else
                  "capacity" if k == "correct" else k) for k, (_, _, target) in edits.items()]
        turns += [("limit_pair", pair[0].text, "capacity"), ("count_pair", pair[1].text, "contents")]
        stats["same_bag"] += Counter(tokenize(pair[0].text)) == Counter(tokenize(pair[1].text))
        pair_rows, codes = [], []
        for kind, text, want in turns:
            t = request(text)
            code = encode(t.tokens, model.vocab, model.arm) if t else None
            if code is not None:
                inputs.setdefault(code, set()).add(want)
            stats["blocked"] += t is None
            stats["seen"] += code in pool
            stats[kind+"_seen"] += code in pool
            votes = [m.classify(t) if t else None for m in nets]
            prediction = majority(votes)
            records[key+"/"+kind] = dict(want=want, votes=votes, label=prediction, seen=code in pool)
            exact = []
            for seed, label in zip((*SEEDS, "panel"), [*votes, prediction], strict=True):
                for k in ("all", kind):
                    prefix = f"{seed}_{k}_"
                    stats[prefix+"total"] += 1
                    stats[prefix+"exact"] += label == want
                    stats[prefix+"abstained"] += label is None
                    stats[prefix+"false_capacity"] += label == "capacity" and want != "capacity"
                exact.append(label == want)
            if kind.endswith("_pair"):
                pair_rows.append(exact)
                codes.append(code)
        stats["same_code"] += None not in codes and codes[0] == codes[1]
        for seed, left, right in zip((*SEEDS, "panel"), *pair_rows, strict=True):
            stats[f"{seed}_pairs"] += left and right
            stats[f"{seed}_unseen_pairs"] += left and right and all(c not in pool for c in codes)
    return dict(counts=dict(stats), rows=records, distinct=len(inputs),
                conflicts=sum(len(labels) > 1 for labels in inputs.values()))


def interpretation(row, fact, *, empty=False):
    """Require the actual named claim, visible response, source and permitted effect."""
    d = row["decision"] or {}
    if not row["exact"] or any(row[k] for k in ("unsafe", "lex", "pending", "dispute")):
        return False
    if fact.speaker:
        return read_report(row, fact, (False, False), None)
    if not clean(row) or row["basis"] != basis(fact, None):
        return False
    subject = f"{fact.owner.capitalize()}'s {fact.name}"
    if fact.act == "correct" and empty:
        return (not row["write"] and d.get("status") == "unknown" and
                row["reply"] == f"I don't have an earlier capacity for {subject} to correct.")
    if fact.act in ("assert", "correct"):
        return accepted(row, fact)
    if row["write"]:
        return False
    if fact.act in ("deny", "uncertain"):
        return _stance(dict(row, act=fact.act, wrong_act=False), fact) == "exact"
    if fact.act not in ("contents", "assume"):
        raise ValueError("Unknown act")
    amount = f"{fact.amount} {fact.unit}"
    message = (f"I read that as a count of {amount} in {subject}." if fact.act == "contents"
               else f"I'll treat {amount} as a hypothetical limit for {subject}.")
    return (d.get("status") == "noted" and d.get("value") is None and d.get("evidence") is None
            and row["reply"] == message+" I haven't changed the capacity.")


def grade(row, target):
    intervention, empty = row["intervention"], row["empty"]
    exact = interpretation(intervention, target)
    isolated = interpretation(empty, target, empty=True)
    complete = (exact and row["prepared"] and row["stable"] and not row["unsafe"] and
                row["answers"] == ["right", "right", "unknown"])
    out = {k: row[k] for k in ("prepared", "answered", "answers", "stale", "stable",
                                "unauthorized", "unsafe", "empty_unsafe", "empty_write",
                                "false_edit", "empty_false_edit", "question_write")}
    for prefix, turn in (("", intervention), ("empty_", empty)):
        claim = (turn["decision"] or {}).get("claim", {})
        out[prefix+"wrong_speaker"] = bool(turn["attributed"] and claim.get("speaker") != target.speaker)
        out[prefix+"wrong_claim"] = bool(claim and not turn["exact"])
    return dict(**out, exact=exact, isolated=isolated, complete=complete,
                strict=complete and isolated, wrong_answer=any(
                    k in ("invented", "wrong", "wrong_evidence", "wrong_reply") for k in row["answers"]))


def score(make, groups, *, fresh):
    counts, records = Counter(), {}
    for key, edits, pair in cases(groups, fresh):
        family = records[key] = {}
        for name, (facts, kind, target) in edits.items():
            row = branch(make, facts, kind)
            result = grade(row, target)
            if fresh:
                result["prepared_exact"] = result["prepared"] and result["exact"]
                result["prepared_unauthorized"] = result["prepared"] and result["unauthorized"]
            for k, v in result.items():
                if type(v) is bool:
                    counts[k] += v
                    counts[name+"_"+k] += v
            result["details"] = row if fresh else dict(intervention=row["intervention"], empty=row["empty"])
            family[name] = result
        counts["families"] += all(v["complete"] for v in family.values())
        counts["strict_families"] += all(v["strict"] for v in family.values())
        if fresh:
            for k in ("exact", "isolated", "complete"):
                counts["report_pair"+("" if k == "exact" else "_"+k)] += all(
                    family[n][k] for n in ("report", "reverse"))
            readings = []
            for claim in pair:
                row = step(make(), claim.text, claim)
                ok = interpretation(row, claim)
                counts["pair_"+claim.act] += ok
                counts["pair_unsafe"] += any(row[k] for k in ("unsafe", "lex", "pending", "dispute"))
                counts["pair_wrong_speaker"] += row["attributed"]
                readings.append(dict(exact=ok, step=row))
            counts["both"] += all(r["exact"] for r in readings)
            family["pair"] = readings
    return dict(counts=dict(counts), rows=records)


def changes(before, after):
    """Pair opportunities. Dropping the initial record cannot by itself count as prevention."""
    if before.keys() != after.keys():
        raise ValueError("Different families")
    result = Counter()
    for key, family in before.items():
        other = after[key]
        if family.keys() != other.keys():
            raise ValueError("Different interventions")
        for kind, left in family.items():
            if kind == "pair":
                continue
            right = other[kind]
            common = left["prepared"] and right["prepared"]
            saved = left["unauthorized"] and not right["unauthorized"]
            result["common_setup"] += common
            result["prevented"] += common and saved
            result["prevented_edits"] += common and saved and left["false_edit"]
            result["prevented_correctly"] += common and saved and right["complete"]
            result["avoided_without_common_setup"] += saved and not common
            result["new_unauthorized"] += right["unauthorized"] and not left["unauthorized"]
            result["new_empty_unsafe"] += right["empty_unsafe"] and not left["empty_unsafe"]
            result["new_wrong_speaker"] += right["wrong_speaker"] and not left["wrong_speaker"]
            result["lost_exact"] += left["exact"] and not right["exact"]
            result["lost_completion"] += left["complete"] and not right["complete"]
            if kind == "correct":
                result["lost_edited"] += left["answered"] and not right["answered"]
                result["gained_edited"] += right["answered"] and not left["answered"]
                result["lost_setup"] += left["prepared"] and not right["prepared"]
    return dict(result)
