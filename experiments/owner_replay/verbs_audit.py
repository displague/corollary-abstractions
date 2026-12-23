"""Check individual decisions, updates and final source chains after unblinding."""
from collections import Counter

from experiments.owner_choice import learn
from . import live_score, observer_audit, verbs


def oracle(rows, labels, dictionary):
    """Privileged positions and quantities. No conversation or routing claims."""
    from .verbs_score import measure
    results = {}
    for method in (*verbs.COLUMNS, "shuffled", "other"):
        values = []
        for i, x in enumerate(labels):
            tokens = learn.tokenize(rows[i//8]["branches"][(i//2) % 4])
            word = tokens[x["theirs" if method == "other" else "mine"]-1].casefold()
            s = dictionary.score(word, "minilm" if method == "other" else method)
            changed = x["target"] == x["slot"] and s and s > 0
            values.append(x["fresh"] if changed else x["prior"])
        results[method] = measure(values, labels)
    return results


def confidence(value):
    """Absolute similarity bins are descriptive and do not estimate probability."""
    if not value:
        return "missing_or_zero"
    if abs(value) < .05:
        return "below_05"
    if abs(value) < .15:
        return "05_to_15"
    return "at_least_15"


def matches(event, fact, kind, value):
    return (event["kind"] == kind and event["count"] == value and
            all(event[role] == fact[role].casefold() for role in ("owner", "box")))


def setup(stories, keys, traces):
    counts = Counter(lines=0, accepted=0, aligned=0, mutations=0)
    for i, (r, key) in enumerate(zip(stories, keys, strict=True)):
        for j, fact in enumerate(key["facts"]):
            state = traces[i*8][j]
            counts["lines"] += 1
            if state:
                counts["mutations"] += bool(state["selected"])
                event = state["heard"]
                if event and event["act"] == "assert":
                    counts["accepted"] += 1
                    value = int(next(w for w in learn.tokenize(r["facts"][j]) if w.isdecimal()))
                    counts["aligned"] += matches(event, fact, key["kind"], value)
    return dict(counts)


def judgments(frame, x, kind, target, tokens, counts):
    if not frame:
        return
    counts["review"] += frame["act"] == "review_"+kind
    correct = {}
    for role in ("mine", "theirs"):
        correct[role] = frame[role] == x[role]
    for role in ("owner", "box"):
        pos = frame[role]
        correct[role] = bool(pos and tokens[pos-1].casefold() == target[role].casefold())
    counts.update(correct)
    counts["both_verbs"] += correct["mine"] and correct["theirs"]
    counts["all"] += all(correct.values()) and frame["act"] == "review_"+kind


def trace(stories, keys, labels, traces, sessions):
    if not len(traces) == len(labels) == len(sessions):
        raise ValueError("Incomplete traces")
    counts = Counter(total=0, mine=0, theirs=0, both_verbs=0, owner=0, box=0, all=0, review=0,
                     correct=0, wrong_target=0, unsupported=0, missed=0, inserted=0,
                     misleading=0, rejected_no_edit=0, delegated=0, intercepted=0,
                     explicit_keep=0, false_keep=0, misbound_edit=0, bad_insertion=0)
    grounded = Counter(total=0, selected=0, right_and_selected=0, right_without_source=0,
                       right_and_aligned=0)
    bins = {}
    mistakes = []
    for i, (events, x, recording) in enumerate(zip(traces, labels, sessions, strict=True)):
        if (len(events) != 4 or events[:2] != traces[i-i%8][:2] or events[:3] != traces[i-i%2][:3]
                or recording["replies"][:2] != sessions[i-i%8]["replies"][:2]
                or recording["replies"][:3] != sessions[i-i%2]["replies"][:3]):
            raise ValueError("Prefix changed")
        key = keys[i//8]
        if not i % 2:
            counts["total"] += 1
            step = events[2] or {}
            counts["intercepted"] += not step
            tokens = learn.tokenize(stories[i//8]["branches"][(i//2) % 4])
            frame = step.get("frame")
            target = key["facts"][x["target"]]
            judgments(frame, x, key["kind"], target, tokens, counts)
            counts["delegated"] += bool(frame and step.get("addresses"))
            judgment = step.get("judgment")
            if judgment:
                signed = judgment["used"]
                bucket = bins.setdefault(confidence(signed), Counter(total=0, positive=0, matches=0))
                bucket["total"] += 1
                if signed:
                    bucket["positive"] += signed > 0
                    bucket["matches"] += (signed > 0) == x["user"]
            selected = step.get("selected", [])
            changed = bool(selected)
            correct = False
            if changed:
                row, = selected
                correct = (row["act"] == "edit" and row["count"] == x["fresh"]
                           and row["kind"] == key["kind"] and
                           row["evidence"] == observer_audit.source(events, x["target"], True))
            misbound = changed and not matches(row, target, key["kind"], x["fresh"])
            counts["misbound_edit"] += misbound
            heard = step.get("heard")
            inserted = bool(heard and heard["act"] == "assert" and heard in step["lines"])
            counts["inserted"] += inserted
            bad_insertion = inserted and (not x["user"] or not matches(heard, target, key["kind"], x["fresh"]))
            counts["bad_insertion"] += bad_insertion
            keep = recording["replies"][2][0] == "I'll keep the earlier figure."
            counts["explicit_keep"] += keep
            counts["false_keep"] += keep and x["user"]
            if changed and not x["user"]:
                problem = "unsupported"
            elif changed and not correct:
                problem = "wrong_target"
            elif changed:
                problem = "correct"
            elif x["user"]:
                problem = "missed"
            else:
                problem = "rejected_no_edit"
            counts[problem] += 1
            # Occurrence and semantic agreement are separate. A correct
            # number can come from an incorrectly bound observation.
            misleading = (problem in ("wrong_target", "unsupported") or misbound
                          or bad_insertion or (keep and x["user"]))
            counts["misleading"] += misleading
            if misleading or inserted:
                mistakes.append(dict(first_session=i, issue=problem, inserted=inserted,
                                     misbound=misbound, bad_insertion=bad_insertion, false_keep=keep and x["user"]))
        grounded["total"] += 1
        source = observer_audit.source(events, x["slot"], x["changed"])
        selected = observer_audit.grounded(events[3], source, x["answer"], key["kind"])
        correct = live_score.number(*recording["replies"][-1]) == x["answer"]
        grounded["selected"] += selected
        grounded["right_and_selected"] += selected and correct
        grounded["right_without_source"] += correct and not selected
        if selected and correct:
            grounded["right_and_aligned"] += matches(events[3]["selected"][0], key["facts"][x["slot"]],
                                                     key["kind"], x["answer"])
    return dict(setup=setup(stories, keys, traces), judgments=dict(counts), sources=dict(grounded),
                magnitude={k: dict(v) for k, v in bins.items()}, mistakes=mistakes,
                digest=live_score.digest(traces))
