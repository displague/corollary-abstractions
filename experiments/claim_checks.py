"""Audit the ownership review from source spans and the earlier proposal stream.

No grading keys or learned readers are required. In external mode independently
reconstruct conjunction evidence from the same pinned, annotated training corpus.
"""
from collections import defaultdict
from functools import lru_cache

import action_checks
import expression_checks
from route_checks import require, tokens, word


@lru_cache(maxsize=1)
def conjunctions():
    occurrences = defaultdict(int)
    lines = defaultdict(list)
    for number, raw in enumerate(action_checks.corpus(), 1):
        fields = raw.split("\t")
        if len(fields) != 10 or not fields[0].isdigit() or not fields[1].isalpha():
            continue
        form = fields[1].lower()
        occurrences[form] += 1
        if fields[3] == "CCONJ":
            lines[form].append(number)
    return {form: refs[0] for form, refs in lines.items()
            if len(refs) >= 2 and 2 * len(refs) > occurrences[form]}


def strong_frame(rows, frame, external):
    anchors = frame["links"][0]
    if len({a[0] for a in anchors}) != 1 or action_checks.alignment(anchors) is None:
        return False
    if external:
        for (a, b, line), counts in zip(frame["predicates"], frame["support"], strict=True):
            form = word(rows, a).lower()
            require(form == word(rows, b).lower() and counts == action_checks.supports().get(form),
                    "changed predicate evidence")
    return any(n >= 2 and 2*n > total for n, total in frame["support"])


def participants(rows, frames, chosen, cited, external):
    anchors = {tuple(a) for a in frames[chosen]["links"][0]}
    names = [word(rows, a).lower() for a in frames[chosen]["links"][0]]
    owners = set(names[:2])
    markers = set(map(tuple, frames[chosen]["marks"]))
    at = frames[chosen]["links"][0][0][0]
    lists, contested = [], []
    for turn, row in enumerate(rows[:-1]):
        mentioned = [a for a, name in row.items() if name.lower() in names]
        if not mentioned:
            continue
        if turn == at:
            contested.extend(a for a in mentioned if a not in anchors)
            continue
        if any(t.isascii() and t.isdigit() for t in row.values()):
            contested.extend(a for a in mentioned if a not in markers)
            continue
        # A coordinated introduction consists of two distinct groups, each
        # linked by exactly one token. No assignment is inferred from its order.
        if (turn < at and len(mentioned) == 4 and
                sorted(row[a].lower() for a in mentioned) == sorted(names) and
                (row[mentioned[0]].lower() in owners) == (row[mentioned[1]].lower() in owners)):
            joins = [[a for a in row if left[2] <= a[1] and a[2] <= right[1]]
                     for left, right in zip(mentioned[::2], mentioned[1::2])]
            if all(len(group) == 1 for group in joins):
                spans = [group[0] for group in joins]
                members = list(map(list, mentioned))
                if external:
                    witnesses = [conjunctions().get(row[a].lower()) for a in spans]
                else:
                    candidates = [item for item in cited if item["members"] == members]
                    require(len(candidates) <= 1, "duplicate list certificate")
                    witnesses = [pair[1] for pair in candidates[0]["joins"]] if candidates else []
                    require(not candidates or len(witnesses) == 2 and
                            all(type(n) is int and n > 0 for n in witnesses), "invalid list witness")
                if len(witnesses) == 2 and all(witnesses):
                    lists.append(dict(members=members, joins=[[list(a), n] for a, n in zip(spans, witnesses)]))
                    continue
        contested.extend(mentioned)
    list_members = {tuple(a) for record in lists for a in record["members"]}
    remaining = []
    for i, f in enumerate(frames):
        if i == chosen:
            continue
        other = set(map(tuple, f["links"][0]))
        if not other & list_members or not other <= anchors | list_members:
            remaining.append(i)
    return lists, list(map(list, contested)), remaining


def review(size, sole, direct, has_lists, requests):
    """Closed form of the single binding search with a zero/one request limit."""
    if not size:
        return None
    ids = list(range(size))
    trace = dict(id=None, stop="Budget", checks=0, requests=0,
                 failed=[], removed=[], pending=ids, live=[])
    if size > 32:
        return trace
    initial = sole if size > 1 else direct
    trace.update(checks=size, failed=[[i, i+1, 0] for i in ids if i != initial],
                 pending=[], live=ids)
    if size == 1 and direct == 0:
        trace.update(id=0, stop="Equivalent")
    elif requests:
        trace.update(stop="NoEvidence", requests=1)
        if direct is not None and has_lists:
            trace.update(id=direct, stop="Equivalent", checks=size+1,
                         removed=[[i, 1] for i in ids if i != direct], live=[direct])
    return trace


def audit(history, row, variant, decision, *, external):
    rows = tokens(history)
    frames = row["frames"]
    strong = [i for i, f in enumerate(frames) if strong_frame(rows, f, external)]
    # The earlier worker reports its own abstention reason in gap; most such
    # labels describe a full proposal pool rather than a failed enumeration.
    clear = row["gap"] in (None, "competing", "scope", "assignment", "predicate") and not row["cautions"]
    sole = strong[0] if clear and len(strong) == 1 and frames[strong[0]]["answers"][2] is not None else None
    lists, contested, remaining = ([], [], []) if sole is None else participants(
        rows, frames, sole, decision["lists"], external)
    direct = sole if not contested and not remaining else None
    bare = direct if all(len(rows[item["members"][0][0]]) == 6 for item in lists) else None
    off = review(len(frames), sole, direct, bool(lists), 0)
    on = review(len(frames), sole, direct, bool(lists), 1)
    expected = dict(strong=strong, sole=sole, direct=direct, bare=bare, lists=lists,
                    contested=contested, remaining=remaining, off=off, on=on)
    for label, value in expected.items():
        require(label in decision and decision[label] == value, f"changed ownership review: {label}")
    selected = on["id"] if on is not None else None
    unit = expression_checks.term(row, variant, "text")
    if selected is not None and unit is not None:
        f = frames[selected]
        claim = f["answers"][2][f["who"]]
        expression_checks.verify_reply(history, f, claim, action_checks.text(history, unit), decision["spoken"])
        require(decision["ask"] is None, "answer plus clarification")
    else:
        prompt = ("Which exact unit is shared by the measurements and the question?" if selected is not None
                  else row["ask"] or "Which item did each person actually receive?")
        require(decision["spoken"] is None and decision["ask"] == prompt,
                "ownership refusal or clarification drift")
