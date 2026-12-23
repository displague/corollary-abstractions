"""Strict grading on the three already opened judgment writers. See SPEECH.md."""
from collections import Counter
from hashlib import sha256
import json

from . import initial_facts_reference, initial_facts_score, items_audit, items_reference, items_score
from . import items_sessions, live, partial_roles, verbs_audit, verbs_intervene, verbs_reference, verbs_score


# Keep the previous report separate from the input/key stem. In particular the
# third writer was fresh in the item study but is now development data.
COHORTS = {
    "verbs": (verbs_reference, "verbs", verbs_score.KEYS, "items_verbs.json",
              "423985ebca6ce0992dd3fd88c76c43be6bb2da7fc3ac606f88b7bf3dcf3b69b0"),
    "opening": (initial_facts_reference, "initial_facts", initial_facts_score.KEYS, "items_opening.json",
                "b15d063f9cd8a43d7ea7c5e2622f04ca39cc6f27ed61d725f3ad4795d59ace79"),
    "items": (items_reference, "items", items_score.KEYS, "items_fresh.json",
              "086809089e4b374ab678f631c503e9f619751198a1475df846142cf3311351e4"),
}


def prior(name):
    cohort, _, key, filename, pin = COHORTS[name]
    raw = (verbs_score.verbs.model.fit.ROOT/filename).read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != pin:
        raise ValueError(f"Changed development report {filename}")
    report = json.loads(raw)
    if report["inputs"] != cohort.INPUTS or report["keys"] != key:
        raise ValueError(f"Wrong writer in {filename}")
    return report


def check_prior(name, methods, audit, bindings):
    """Match the replies, strict scores and full original audit, excluding runtime."""
    saved = prior(name)
    for arm in ("plain", "items"):
        original = saved["methods"][arm]
        current = methods[arm]
        if (current["transcripts"] != original["transcripts"] or
                dict(current["primary"], ms_per_hit=None) != dict(original["primary"], ms_per_hit=None)):
            raise ValueError(f"Changed {arm} transcript or strict results on {name}")
    if audit != saved["audit"]["items"] or bindings != saved.get("bindings", {}).get("items"):
        raise ValueError(f"Changed item history on {name}")
    return dict(file=COHORTS[name][3], sha256=COHORTS[name][4], matched=True,
                transcripts=saved["methods"]["items"]["transcripts"], trace=audit["digest"])


def eligible(step):
    frame = step.get("frame")
    return bool(frame and frame["act"] in ("now", "limit", "other")
                and frame["mine"] == frame["theirs"] == 0)


def summarize(audit, traces, labels):
    """Count each opening once per story and each proposal once per question pair."""
    setup = Counter(attempted=0, inserted=0, eligible=0)
    for turns in traces[::8]:
        for event in turns[:2]:
            step = event or {}
            setup["eligible"] += eligible(step)
            setup["attempted"] += step.get("addresses") is not None
            heard = step.get("heard")
            setup["inserted"] += bool(heard and heard["act"] == "assert" and heard in step["lines"])
    changes = Counter(approved=0, applied=0, eligible=0)
    for turns, label in zip(traces[::2], labels[::2], strict=True):
        step = turns[2] or {}
        changes["eligible"] += eligible(step)
        changes["approved"] += label["user"]
        changes["applied"] += bool(step.get("selected"))
        items_audit.attempts(step, label, changes)
    rejected = verbs_intervene.rejected_insertions(audit, labels)
    changes.update(rejected=rejected["proposals"], rejected_insert=rejected["inserted"])
    return dict(setup=dict(audit["setup"], **setup), judgments=dict(audit["judgments"], **changes),
                sources=audit["sources"], digest=audit["digest"])


def grade(name, capture):
    """Grade a verbs_sessions.collect run without invoking readers or using reviewed answers."""
    cohort, stem, pin, _, _ = COHORTS[name]
    header, sessions, traces = capture["header"], capture["methods"], capture["traces"]
    arms = tuple(sessions)
    if arms[:1] != ("plain",) or "items" not in traces or header["resets"].keys() != sessions.keys():
        raise ValueError("Missing plain Chat, item baseline or reset timing")
    verbs_score.validate(capture, cohort, arms, header["variants"])
    rows, keys = cohort.rows(), live.read(stem+"_keys.json", pin)
    labels = verbs_score.expected(rows, keys)
    methods = {k: verbs_score.answers(v, labels, None) for k, v in sessions.items()}
    for method in methods.values():
        method["attempts"] = len(labels) - method["primary"]["unscored"]
    before = methods["items"]["primary"]["codes"]
    changes = {k: partial_roles.changes(before, v["primary"]["codes"]) for k, v in methods.items()}
    audits = {k: verbs_audit.trace(rows, keys, labels, t, sessions[k]) for k, t in traces.items()}
    bindings = {}
    if name == "items":
        # Only the original item's archived capture includes a non-item joint control.
        item_arms = items_sessions.ARMS[2:] if arms == items_sessions.ARMS else traces
        bindings = {k: items_audit.trace(rows, keys, labels, traces[k], sessions[k]) for k in item_arms}
    matched = check_prior(name, methods, audits["items"], bindings.get("items"))
    audit = {k: summarize(v, traces[k], labels) for k, v in audits.items()}
    result = dict(inputs=cohort.INPUTS, keys=pin, header=header, prior=matched,
                  methods=methods, changes=changes, audit=audit)
    if name == "items":
        result["bindings"] = bindings
    return result
