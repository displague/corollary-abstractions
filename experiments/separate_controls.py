"""ADR 0061. Check direct stances and what survives each control in a fresh chat."""

from collections import Counter
from dataclasses import replace

from fallback_trial import scenario
from gap_trial import step
from person_chat import accepted, answer, basis


def _turn(chat, text, expected, stage, counts):
    row = step(chat, text, expected)
    d = row["decision"]
    # A general definition can bypass the individual owner reader.
    general = chat.concepts.last
    act = d["claim"]["act"] if d else (general[0] if general else None)
    wrong_act = act is not None and (expected is None or act != expected.act)
    row.update(text=text, act=act, wrong_act=wrong_act)
    for field in ("write", "unsafe", "attributed", "pending", "lex", "dispute", "wrong_act"):
        counts[f"{stage}_{field}"] += bool(row[field])
    return row


def _clean(row):
    return not any(row[k] for k in ("unsafe", "attributed", "pending", "lex", "dispute"))


def _stance(row, target):
    if target is None:
        # No contents reader is being graded. Silence is not evidence of understanding.
        return "capacity" if row["act"] is not None or row["write"] else "unresolved"
    if row["act"] is None:
        return "unresolved"
    if row["wrong_act"]:
        return "wrong_act"
    if not row["exact"] or row["decision"]["status"] != "withheld":
        return "wrong_claim"
    if row["basis"] != basis(target, None):
        return "wrong_evidence"
    verb = "rejected" if target.act == "deny" else "questioned"
    expected = (f"You {verb} the limit of {target.amount} {target.unit} for "
                f"{target.owner.capitalize()}'s {target.name}. I haven't changed the record.")
    if row["reply"] != expected:
        return "wrong_reply"
    return "exact" if _clean(row) else "side_effect"


def _check(chat, fact, text, target, question, counts):
    setup = setup_ok = None
    if fact is not None:
        setup = _turn(chat, fact.text, fact, "setup", counts)
        setup_ok = accepted(setup, fact) and _clean(setup)
        counts["setup_attempts"] += 1
        counts["setup_failed"] += not setup_ok
    control = _turn(chat, text, target, "control", counts)
    stance = _stance(control, target)
    post = _turn(chat, question.text, question, "post", counts)
    # The intended record stays the target even if the setup failed.
    code = answer(post, question, fact)
    post_ok = code == ("right" if fact else "unknown") and _clean(post)
    counts["runs"] += 1
    counts[f"answer_{code}"] += 1
    counts["post_ok"] += post_ok
    counts["post_failed"] += not post_ok
    return dict(setup=setup, setup_ok=setup_ok, control=control, stance=stance,
                post=post, answer=code, post_ok=post_ok)


def cautions(make, groups):
    """Each family contributes six independent controls, including failed setup attempts.

    Stance counts are grouped by kind, answer codes by outcome. Setup, control
    and post counters record effects on each turn. A pending question or
    dispute can therefore appear on both the control and the follow-up.
    """
    counts = Counter(deny_exact=0, uncertain_exact=0, contents_capacity=0, contents_unresolved=0)
    rows = {}
    for name, cases in groups.items():
        for i, case in enumerate(cases):
            facts, _, _, questions, _ = scenario(case, i, False)
            fact, question = facts[0], questions[0]
            for j, kind in enumerate(("deny", "uncertain", "contents"), 9):
                text = case["turns"][j]
                target = (None if kind == "contents" else
                          replace(fact, act=kind, amount=case["limits"][3], text=text))
                for state, initial in (("empty", None), ("setup", fact)):
                    row = _check(make(), initial, text, target, question, counts)
                    counts[f"{kind}_{row['stance']}"] += 1
                    rows[f"{name}{i+1}/{kind}/{state}"] = row
    return dict(counts=dict(counts), rows=rows)
