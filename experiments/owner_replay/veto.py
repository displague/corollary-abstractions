"""Assertion-only veto on two opened cohorts. See VETO.md. Run as a module."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import torch

from experiments import role_session
from experiments.owner_choice import learn, plain
from . import initial_facts_reference, initial_facts_score, items_sessions, live, live_score
from . import observer_model, observer_sessions, observer_vote, partial_roles, verbs_audit
from . import verbs_intervene, verbs_reference, verbs_score, verbs_sessions


BASELINE = "195309956d5aa738ed5929bd2ad90a43e5f44ea517303ae428df2bb5e31b8af0"
ARMS = ("combined", "panel", "sparse")


class Candidate(partial_roles.Candidate):
    """A second reading can only veto an otherwise eligible assertion."""
    def __init__(self, base, arm):
        if arm not in ARMS[1:]:
            raise ValueError("Unknown veto")
        super().__init__(base, "combined")
        self.arm = arm

    def observe(self, tokens, text, value):
        act = self.panel(tokens).act if self.arm == "panel" else self.sparse.scores(tokens)[1]
        if act != "assert":
            return self.advance(None)
        return super().observe(tokens, text, value)


def make(factory, arm, *, reference=False):
    if arm == "combined":
        return partial_roles.make(factory, arm, reference=reference)
    base = factory("reference" if reference else "items")
    if reference:
        # The earlier reader carried by items is normally native even on its reference path.
        base.panel = base.panel.reference
    return Candidate(base, arm)


def replay(factory, arm, prompts):
    """Match complete replies, bindings, evidence and history on every turn."""
    from dialogue import Chat

    native, python = (Chat(candidate=make(factory, arm, reference=ref)) for ref in (False, True))
    for chat in (native, python):
        observer_sessions.prepare(chat)
    panel = native.candidate.panel
    calls, retries = panel.calls, panel.fallbacks
    sessions, traces = [], []
    for prompt in prompts:
        turns, events = verbs_sessions.trace(native, prompt)
        if verbs_sessions.trace(python, prompt) != (turns, events):
            raise ValueError(f"Python trace mismatch on {arm}, session {len(sessions)}")
        sessions.append(dict(replies=turns))
        traces.append(events)
    parity = dict(sessions=len(sessions), turns=sum(map(len, traces)),
                  observer_calls=panel.calls-calls, retries=panel.fallbacks-retries)
    if arm == "panel" and parity["observer_calls"] <= parity["retries"]:
        raise ValueError("Missing native observer work")
    return sessions, traces, parity


def evaluate(factory, name, cohort, pin, frozen):
    prompts = cohort.schedule()
    recordings = {arm: replay(factory, arm, prompts) for arm in ARMS}
    rows = cohort.rows()
    keys = live.read(name+"_keys.json", pin)
    labels = verbs_score.expected(rows, keys)
    methods = {}
    for arm, (sessions, traces, parity) in recordings.items():
        answers = [live_score.number(*s["replies"][-1]) for s in sessions]
        scores = verbs_score.measure(answers, labels)
        audit = verbs_audit.trace(rows, keys, labels, traces, sessions)
        result = dict(scores=scores, attempts=sum(n is not None for n in answers),
                      transcripts=live_score.digest([s["replies"] for s in sessions]),
                      trace=audit["digest"], parity=parity, setup=audit["setup"],
                      sources=audit["sources"], judgments=audit["judgments"],
                      mistakes=audit["mistakes"],
                      rejected_insertions=verbs_intervene.rejected_insertions(audit, labels))
        if arm == "combined":
            if any(frozen[k] != v for k, v in result.items() if k not in ("parity", "attempts")):
                raise ValueError(f"Changed combined replay on {name}")
        else:
            result["versus_combined"] = partial_roles.changes(frozen["scores"]["codes"], scores["codes"])
        methods[arm] = result
    return dict(inputs=cohort.INPUTS, keys=pin, methods=methods)


def retention(factory, frozen):
    from dialogue import Chat
    import whole_chat

    whole_chat.validate_cases(whole_chat.CASES)
    prompts = [c.turns for c in whole_chat.CASES]
    methods = {}
    for arm in ARMS:
        scores, replies = role_session._scripts(Chat, make(factory, arm), whole_chat)
        sessions, traces, parity = replay(factory, arm, prompts)
        reports = {}
        for case, session, turns, events in zip(whole_chat.CASES, sessions, replies, traces, strict=True):
            if turns != [r[0] for r in session["replies"]]:
                raise ValueError(f"Changed script replies during tracing on {arm}")
            if case.group == "reports":
                step = events[1] or {}
                reports[case.name] = dict(statement=case.turns[1], replies=turns,
                                          heard=step.get("heard"), history=step.get("lines"))
        if arm == "combined" and (scores != frozen["scripts"]["candidate"] or reports != frozen["reports"]):
            raise ValueError("Changed combined scripts or report histories")
        methods[arm] = dict(scores=scores, reports=reports, trace=live_score.digest(traces), parity=parity)
    return methods


def summary(cohorts, scripts):
    results = {}
    for arm in ARMS:
        rows = [c["methods"][arm] for c in cohorts]
        denial = scripts[arm]["reports"]["denial_after_fact"]
        history = denial["history"]
        if not history or len(history) != 2 or history[1] != denial["heard"]:
            raise ValueError("Missing or inconsistent denial trace")
        counts = dict(rejected_insertions=sum(r["rejected_insertions"]["inserted"] for r in rows),
                      rejected_proposals=sum(r["rejected_insertions"]["proposals"] for r in rows),
                      bad_insertions=sum(r["judgments"]["bad_insertion"] for r in rows),
                      misbound_edits=sum(r["judgments"]["misbound_edit"] for r in rows),
                      prior_retained=history[0] is not None, denial_inserted=history[1] is not None,
                      sessions=sum(len(r["scores"]["codes"]) for r in rows),
                      attempts=sum(r["attempts"] for r in rows),
                      right=sum(r["scores"]["right"] for r in rows),
                      wrong=sum(r["scores"]["wrong"] for r in rows))
        counts["coverage"] = round(counts["attempts"]/counts["sessions"], 5)
        if arm != "combined":
            counts.update({k: sum(r["versus_combined"][k] for r in rows)
                           for k in rows[0]["versus_combined"]})
        results[arm] = counts
    before, after = results["combined"], results["panel"]
    if not before["denial_inserted"] or not before["rejected_insertions"]:
        raise ValueError("Vacuous insertion control")
    predictions = dict(blocked_denial=not after["denial_inserted"],
                       halved=2*after["rejected_insertions"] <= before["rejected_insertions"],
                       lost_over_eight=after["lost"] > 8)
    return dict(methods=results, predictions=predictions)


def run():
    import whole_chat

    raw = (learn.ROOT/"results"/"partial_roles.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != BASELINE:
        raise ValueError("Changed baseline ledger")
    saved = json.loads(raw)
    factory = items_sessions.Factory()
    prior = factory.joint.prior
    if (not isinstance(prior, observer_vote.Factory) or not isinstance(prior.panel, observer_vote.Fused)
            or len(prior.panel.reference.models) != 3):
        raise ValueError("Expected the previous observer panel")
    header = {k: factory.header[k] for k in saved["header"]}
    header.update(baseline=BASELINE, observer=observer_model.PIN, seeds=learn.SEEDS)
    # Even distinct non-assert votes can produce identical histories. Check all five outputs.
    lines = {line for case in whole_chat.CASES for line in case.turns}
    for cohort in (verbs_reference, initial_facts_reference):
        lines.update(line for prompt in cohort.schedule() for line in prompt)
    header["observer_parity"] = observer_vote.compare(prior.panel, sorted(lines))
    verbs = evaluate(factory, "verbs", verbs_reference, verbs_score.KEYS,
                     saved["verbs"]["methods"]["combined"])
    initial = evaluate(factory, "initial_facts", initial_facts_reference, initial_facts_score.KEYS,
                       saved["initial_facts"]["methods"]["combined"])
    scripts = retention(factory, saved["retention"]["combined"])
    return dict(header=header, verbs=verbs, initial_facts=initial, scripts=scripts,
                summary=summary((verbs, initial), scripts))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
