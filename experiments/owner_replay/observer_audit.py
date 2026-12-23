"""Attribute omissions and incorrect revisions independently of spoken answers."""
from collections import Counter
import re

from . import live, live_score, observer_fit as fit, repair_fit, repair_trial


def source(events, position, edited=False):
    indices = (position, 2) if edited else (position,)
    if any(events[i] is None for i in indices):
        return None
    return [events[i]["index"] for i in indices]


def selected(state):
    if state and state["has_source"] and len(state["selected"]) == 1:
        return state["selected"][0]


def grounded(state, origin, value, kind):
    row = selected(state)
    return bool(row and row["evidence"] == origin and row["act"] in ("assert", "edit")
                and row["count"] == value and (kind is None or row["kind"] == kind))


def addressed(event, role, expected):
    # A tie or an invalid nonzero pointer is not evidence for an absent role.
    if not event or not event["heard"] or not event["addresses"]:
        return False
    if expected is None:
        return event["addresses"][role] == 0
    return event["heard"][role] == expected.casefold()


def setup(rows, keys, traces, fresh):
    counts = Counter(total=32, heard=0, asserted=0, edits=0)
    for i, (story, key) in enumerate(zip(rows, keys, strict=True)):
        for k, text in enumerate(story["facts"]):
            state = traces[i*8]["events"][k]
            fact = state and state["heard"]
            heard = bool(fact and fact["count"] == repair_trial.amount(text))
            asserted = heard and fact["act"] == "assert"
            counts["heard"] += heard
            counts["asserted"] += asserted
            counts["edits"] += bool(fact and fact["act"] == "edit")
            if fresh:
                target = key["facts"][k]
                roles = {r: addressed(state, r, target[r]) for r in fit.ROLES}
                counts.update(roles)
                prop = heard and fact["kind"] == key["kind"]
                counts["property"] += prop
                counts["accepted_property"] += prop and asserted
                counts["all"] += prop and asserted and all(roles.values())
                group = "first_hand" if target["observer"] is None else "endorsed"
                counts[group+"_total"] += 1
                counts[group+"_asserted"] += asserted
    return dict(counts)


def setup_edits(traces):
    """Inspect each distinct two-turn prefix in both orders, before any probe."""
    attempts = 0
    mutations = []
    for j in range(0, len(traces), 4):
        for i, event in enumerate(traces[j]["events"][:2]):
            if not event:
                continue
            if event["heard"] and event["heard"]["act"] == "edit":
                attempts += 1
            if event["selected"]:
                row, = event["selected"]
                if i != 1 or row["act"] != "edit" or row["evidence"] != [1, 2]:
                    raise ValueError("Unexpected setup mutation")
                mutations.append(dict(first_session=j, evidence=row["evidence"]))
    return dict(prefixes=len(traces)//4, attempts=attempts, mutations=mutations)


def revisions(labels, keys, traces, fresh):
    edits = Counter(total=64, correct=0, wrong=0, unsupported=0, missed=0,
                    recognized=0, control_assertions=0)
    mistakes = []
    for j in range(0, len(labels), 2):
        events = traces[j]["events"]
        if events[:3] != traces[j+1]["events"][:3]:
            raise ValueError("Different histories before the question")
        event = events[2]
        heard = event and event["heard"]
        act = heard and heard["act"]
        key = keys[j//8]
        x = labels[j]
        if x["edit"]:
            edits["recognized"] += act == "edit"
        else:
            edits["control_assertions"] += act == "assert"
            if fresh:
                edits["control_act"] += act == key["control"]
        # Inspect the actual mutation even if the final question got no reply.
        row = None
        if event and event["selected"]:
            row, = event["selected"]
            if row["act"] != "edit" or row["count"] != x["fresh"]:
                raise ValueError("Inconsistent third-turn revision")
        position = key["targets"][x["order"]] ^ x["order"]
        if not x["edit"]:
            if row is None:
                continue
            code = "unsupported"
        elif row is None:
            code = "missed"
        elif row["evidence"] != source(events, position, True):
            code = "wrong"
        else:
            code = "correct"
        edits[code] += 1
        if code in ("wrong", "unsupported"):
            mistakes.append(dict(first_session=j, problem=code, evidence=row["evidence"]))
    if edits["correct"] + edits["wrong"] + edits["missed"] != 32:
        raise ValueError("Expected 32 opportunities to correct")
    return dict(**edits, mistakes=mistakes)


def recall(labels, keys, traces, records):
    before = Counter(total=0)
    groups = {k: Counter(total=0) for k in ("changed", "untouched", "control")}
    for j, (x, trace, spoken) in enumerate(zip(labels, traces, records, strict=True)):
        prefix = traces[j-j%4+j%2]["before"]
        events = trace["events"]
        if events[:2] != traces[j-j%4+j%2]["events"][:2]:
            raise ValueError("Different prefix before third turn")
        pos = x["slot"] ^ x["order"]
        kind = keys[j//8].get("kind")
        prior = live_score.number(prefix["spoken"], False) == x["prior"]
        first = grounded(prefix["state"], source(events, pos), x["prior"], kind)
        if j % 4 < 2:
            before.update(total=1, value=prior, grounded=first, both=prior and first)
        after = live_score.number(*spoken["replies"][-1]) == x["answer"]
        last = grounded(events[3], source(events, pos, x["changed"]), x["answer"], kind)
        group = "changed" if x["changed"] else "untouched" if x["edit"] else "control"
        groups[group].update(total=1, value=after, grounded=last, both=after and last,
                             retained=prior and first and after and last,
                             lost=prior and first and not (after and last))
    return dict(before=dict(before), **{k: dict(v) for k, v in groups.items()})


def mask(text):
    return tuple(repair_fit.mask(text)[0])


def shortcuts(rows, keys):
    counts = {}
    for name, f in (("numbers", lambda t: len(re.findall(r"\d+", t))),
                    ("words", lambda t: len(t.split())),
                    ("tokens", lambda t: len(mask(t))),
                    ("characters", len),
                    ("punctuation", lambda t: len(re.findall(r"[^\w\s]", t)))):
        pairs = [(f(r["a"]), f(r["b"]), k["edit"]) for r, k in zip(rows, keys, strict=True)]
        counts[name] = dict(ties=sum(a == b for a, b, _ in pairs),
                            larger=sum(("a" if a >= b else "b") == edit for a, b, edit in pairs),
                            smaller=sum(("a" if a <= b else "b") == edit for a, b, edit in pairs))
    # Compare literal wording with numbers masked. Does not rule out paraphrases.
    training = {mask(r.text) for r in fit.examples()}
    training.update(mask(t) for module in (fit.repair_chat, repair_trial)
                    for r in repair_trial.read("blind", module.INPUTS)
                    for t in (*r["facts"], r["a"], r["b"], *r["questions"]))
    old = {mask(t) for seq in live.schedule() for t in seq}
    new = {mask(t) for seq in live.schedule(rows) for t in seq}
    return dict(pairs=counts, a_edits=sum(k["edit"] == "a" for k in keys),
                masked=dict(unique=len(new), training=len(new & training), previous=len(new & old)))


def audit(rows, keys, methods, traces, fresh):
    labels = live_score.expected(rows, keys)
    return dict(shortcuts=shortcuts(rows, keys), observation={
        arm: dict(setup=setup(rows, keys, trace, fresh),
                  setup_edits=setup_edits(trace),
                  revisions=revisions(labels, keys, trace, fresh),
                  recall=recall(labels, keys, trace, methods[arm]),
                  digest=live_score.digest(trace)) for arm, trace in traces.items()})
