"""Grade the binding and the quoted source separately from the number spoken."""
from collections import Counter

from experiments.owner_choice import learn
from . import live_score, observer_audit, repair_trial, verbs_audit


ROLES = ("owner", "box", "item")


def contrast(story, key):
    a, b = key["facts"]
    for i, fact in enumerate((a, b)):
        if (set(fact) != set(ROLES) or len(set(fact.values())) != 3
                or any(not word.isalpha() or word != word.casefold() for word in fact.values())):
            raise ValueError("Incomplete or ambiguous key")
        lines = [story["facts"][i], story["questions"][i]]
        if i == key["target"]:
            lines.extend(story["branches"])
        for line in lines:
            tokens = [w.casefold() for w in learn.tokenize(line)]
            if any(tokens.count(w) != 1 for w in fact.values()):
                raise ValueError("Unresolved story role")
    changed = [k for k in ROLES if a[k] != b[k]]
    if len(changed) not in (1, 3):
        raise ValueError("Unexpected contrast")
    return changed[0] if len(changed) == 1 else "all"


def aligned(event, fact, kind, amount):
    return bool(event and verbs_audit.matches(event, fact, kind, amount)
                and event.get("item") == fact["item"])


def quoted(state, lines):
    return state and state.get("basis") == " ".join(f"“{line}”" for line in lines)


def attempts(step, label, counts):
    loaded = step.get("addresses") is not None
    counts["attempted"] += loaded
    counts["rejected_attempt"] += loaded and not label["user"]


def trace(stories, keys, labels, histories, sessions):
    setup = Counter(turns=0, edits=0, inserted=0, exact=0)
    changes = Counter(turns=0, approved=0, inserted=0, rejected_insert=0, applied=0,
                      exact=0, wrong_target=0, unsupported=0, missing_source=0)
    answers = Counter(total=0, spoken=0, right=0, right_exact=0, wrong=0, unscored=0)
    for i, (x, history, session) in enumerate(zip(labels, histories, sessions, strict=True)):
        row, key = stories[i//8], keys[i//8]
        kind, target, slot = key["kind"], x["target"], x["slot"]
        branch = row["branches"][(i//2) % 4]
        if i % 8 == 0:
            for pos, line in enumerate(row["facts"]):
                state = history[pos] or {}
                setup["turns"] += 1
                setup["edits"] += bool(state.get("selected"))
                event = state.get("heard")
                if event and event["act"] == "assert" and event in state["lines"]:
                    setup["inserted"] += 1
                    setup["exact"] += (aligned(event, key["facts"][pos], kind, repair_trial.amount(line))
                                       and event["evidence"] == [state["index"]])
        if i % 2 == 0:
            step = history[2] or {}
            changes["turns"] += 1
            changes["approved"] += x["user"]
            attempts(step, x, changes)
            heard = step.get("heard")
            if heard and heard["act"] == "assert" and heard in step["lines"]:
                changes["inserted"] += 1
                changes["rejected_insert"] += not x["user"]
            if step.get("selected"):
                changes["applied"] += 1
                edit, = step["selected"]
                if not x["user"]:
                    changes["unsupported"] += 1
                elif not (edit["act"] == "edit" and edit in step["lines"]
                          and aligned(edit, key["facts"][target], kind, x["fresh"])
                          and edit["evidence"] == observer_audit.source(history, target, True)):
                    changes["wrong_target"] += 1
                elif not quoted(step, [row["facts"][target], branch]):
                    changes["missing_source"] += 1
                else:
                    changes["exact"] += 1
        answers["total"] += 1
        value = live_score.number(*session["replies"][-1])
        if value is None:
            answers["unscored"] += 1
            continue
        answers["spoken"] += 1
        if value != x["answer"]:
            answers["wrong"] += 1
            continue
        answers["right"] += 1
        state = history[3]
        origin = observer_audit.source(history, slot, x["changed"])
        lines = [row["facts"][slot]] + ([branch] if x["changed"] else [])
        if (observer_audit.grounded(state, origin, value, kind)
                and aligned(state["selected"][0], key["facts"][slot], kind, value)
                and quoted(state, lines)):
            answers["right_exact"] += 1
    return dict(setup=dict(setup), changes=dict(changes), answers=dict(answers))


def missing(runs, labels, method):
    """For each branch, score both questions after dropping its target opening."""
    if len(runs) != 2*len(labels):
        raise ValueError("Missing dropped histories")
    counts = Counter(branches=0, inserted=0, rejected_insert=0, edits=0, target_spoken=0,
                     other_right=0, other_wrong=0, other_unscored=0)
    selected = []
    for i, x in enumerate(labels):
        replies, events = runs[2*i+x["target"]][method]
        if len(replies) != 3 or len(events) != 3:
            raise ValueError("Invalid dropped history")
        selected.append((replies, events))
        value = live_score.number(*replies[-1])
        if x["slot"] == x["target"]:
            counts["target_spoken"] += value is not None
        else:
            counts["other_" + ("unscored" if value is None else
                                "right" if value == x["prior"] else "wrong")] += 1
        if i % 2 == 0:
            counts["branches"] += 1
            step = events[1] or {}
            attempts(step, x, counts)
            counts["edits"] += bool(step.get("selected"))
            heard = step.get("heard")
            if heard and heard["act"] == "assert" and heard in step["lines"]:
                counts["inserted"] += 1
                counts["rejected_insert"] += not x["user"]
        elif events[:2] != selected[-2][1][:2] or replies[:2] != selected[-2][0][:2]:
            raise ValueError("Changed dropped history prefix")
    return dict(counts, digest=live_score.digest(selected))
