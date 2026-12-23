"""Development-only 2x2 replay of PARTIAL.md. Run as a module and capture stdout."""
from collections import Counter
import json
import sys
from unittest.mock import patch

import torch

from experiments import role_session
from experiments.owner_choice import learn, plain
from . import counted_panels, initial_facts_reference, initial_facts_score, items, items_sessions
from . import live, live_score, observer_sessions, verbs_audit, verbs_intervene, verbs_reference
from . import verbs_score, verbs_sessions


# Frozen four-turn item reply and trace digests, in the original schedule order.
FROZEN = {
    "verbs": ("bf8b8343de24ef052165108f96502836a9ba230890aa17788da835e391c92c6e",
              "446baeb001b0d6a8b0d55e6b82a7196de98a805917bf30a54d81aebc7fce4db7"),
    "initial_facts": ("292e3088f1b78765368c9bc6b15c0dd990cdee16a4057f74759091aa91bc9c4e",
                      "89965eb11468aa6c15fded86291f3781f05780c80f696d52f8d91bf6391dbd22"),
}
ARMS = ("plain", "items", "optional", "alternatives", "combined")


def resolve(tokens, p, optional):
    """Resolve an unkeyed reading, keeping a split vote distinct from a zero address."""
    if p.kind not in ("now", "limit"):
        return None, "property"
    if not p.n or not 1 <= p.n <= len(tokens) or not tokens[p.n-1].isdecimal():
        return None, "numeral"

    def word(i):
        if i and 1 <= i <= len(tokens) and tokens[i-1].isalpha():
            return tokens[i-1].casefold()

    owner, item = word(p.owner), word(p.item)
    if not owner or not item or owner == item:
        return None, "owner_or_item"
    if p.box is None:
        return None, "split_box"
    if p.box in (0, p.item):
        reason = "zero_box" if p.box == 0 else "box_at_item"
        return ((p.kind, owner, None, item) if optional else None), reason
    box = word(p.box)
    if not box or box in (owner, item):
        return None, "invalid_box"
    return (p.kind, owner, box, item), "full"


class Observation(items.Observation):
    def names(self, include_item):
        return super().names(include_item) - {None}


class Candidate(items.Candidate):
    """Change only which observations enter memory. Retrieval still requires one source."""
    def __init__(self, base, arm):
        if arm not in ARMS[2:]:
            raise ValueError("Unknown partial-role condition")
        super().__init__(base, base.reader, base.dictionary, base.counted)
        self.optional = arm in ("optional", "combined")
        self.alternatives = arm in ("alternatives", "combined")

    def observe(self, tokens, text, value):
        self.addresses = self.counted(tokens)
        key, _ = resolve(tokens, self.addresses, self.optional)
        if key is None or (not self.alternatives and any(
                r and (r.kind, r.owner, r.box, r.item) == key for r in self.lines[-6:])):
            return self.advance(None)
        kind, owner, box, item = key
        self.heard = Observation(self.index, text, kind, "assert", value, owner, None, None, box,
                                 self.content(tokens), ((self.index, text),), item)
        self.advance(self.heard)
        label = "limit" if kind == "limit" else "current count"
        return f"I read {value} as the {label}.", f"I used your observation “{text}”"


def make(factory, arm, *, reference=False):
    base = factory("reference" if reference else "items")
    return base if arm == "items" else Candidate(base, arm)


def capture(factory, cohort):
    from dialogue import Chat

    prompts = cohort.schedule()
    chats = dict(plain=Chat())
    chats.update({k: Chat(candidate=make(factory, k)) for k in ARMS[1:]})
    run = verbs_sessions.collect(cohort.INPUTS, prompts, dict(factory.header), chats, factory,
                                 "combined", reference=make(factory, "combined", reference=True))
    verbs_score.validate(run, cohort, ARMS, items_sessions.PINS)
    # collect already compared every combined reply and full history against Python.
    for arm in ARMS[1:-1]:
        chat = Chat(candidate=make(factory, arm, reference=True))
        observer_sessions.prepare(chat)
        for prompt, session, trace in zip(prompts, run["methods"][arm], run["traces"][arm], strict=True):
            if verbs_sessions.trace(chat, prompt) != (session["replies"], trace):
                raise ValueError(f"Python history mismatch for {arm}")
    return run


def gates(rows, traces, arm, codes):
    """Count each opening once, including duplicate bindings refused by the frozen policy."""
    optional = arm in ("optional", "combined")
    counts, losses, collisions = Counter(), Counter(), []
    for story, turns, start in zip(rows, traces[::8], range(0, len(traces), 8), strict=True):
        previous = None
        for line, state in zip(story["facts"], turns[:2], strict=True):
            if not state or not state["addresses"]:
                frame = state and state["frame"]
                reason = "intercepted" if not frame else (
                    "act" if frame["act"] not in ("now", "limit") else "speaker")
                losses[reason] += 1
                continue
            key, reason = resolve(learn.tokenize(line), counted_panels.Roles(**state["addresses"]), optional)
            counts[reason] += 1
            accepted = bool(state["heard"])
            duplicate = key is not None and key == previous
            if duplicate:
                collisions.append(dict(story=story["id"], kept_both=accepted, codes=codes[start:start+8]))
            if accepted != (key is not None and (not duplicate or arm in ("alternatives", "combined"))):
                raise ValueError("Opening gate disagrees with trace")
            if not accepted:
                losses["duplicate" if duplicate else reason] += 1
            previous = key
    return dict(total=2*len(rows), counted=sum(counts.values()), roles=dict(counts),
                losses=dict(losses), collisions=collisions)


def changes(before, after):
    pairs = list(zip(before, after, strict=True))
    return dict(gained=sum(a != "+" and b == "+" for a, b in pairs),
                lost=sum(a == "+" and b != "+" for a, b in pairs),
                new_wrong=sum(a != "-" and b == "-" for a, b in pairs),
                wrong_to_unscored=pairs.count(("-", "?")), wrong_to_right=pairs.count(("-", "+")))


def evaluate(factory, name, cohort, pin):
    run = capture(factory, cohort)
    rows, keys = cohort.rows(), live.read(name+"_keys.json", pin)
    labels = verbs_score.expected(rows, keys)
    results = {}
    for arm, sessions in run["methods"].items():
        answers = [live_score.number(*s["replies"][-1]) for s in sessions]
        scores = verbs_score.measure(answers, labels)
        transcript = live_score.digest([s["replies"] for s in sessions])
        results[arm] = dict(scores=scores, transcripts=transcript)
        if arm == "plain":
            continue
        traces = run["traces"][arm]
        audit = verbs_audit.trace(rows, keys, labels, traces, sessions)
        if arm == "items" and (transcript, audit["digest"]) != FROZEN[name]:
            raise ValueError(f"Changed frozen item replay on {name}")
        opening = gates(rows, traces, arm, scores["codes"])
        if opening["total"] - sum(opening["losses"].values()) != audit["setup"]["accepted"]:
            raise ValueError("Incomplete opening accounting")
        results[arm].update(versus_items=changes(results["items"]["scores"]["codes"], scores["codes"]),
                            opening=opening, setup=audit["setup"], judgments=audit["judgments"],
                            rejected_insertions=verbs_intervene.rejected_insertions(audit, labels),
                            sources=audit["sources"], mistakes=audit["mistakes"], trace=audit["digest"])
    shared = initial_facts_score.collisions(keys, labels, {k: dict(primary=r["scores"])
                                                           for k, r in results.items()})
    header = run["header"]
    return dict(inputs=cohort.INPUTS, keys=pin, methods=results, same_owner_and_head=shared,
                parity=dict(full_sessions_per_arm=len(labels), arms=ARMS[1:],
                            counted_calls=header["calls"], retries=header["retries"]))


def retention(factory, arm):
    from dialogue import Chat
    import whole_chat

    run = role_session._run(make(factory, arm), Chat, whole_chat)
    public = run["overall"]
    result = {k: public[k] for k in ("total", "changed", "gains", "losses", "unscored_to_wrong")}
    for method in ("default", "candidate"):
        result[method] = {k: public[method][k] for k in ("correct", "wrong", "unscored", "outputs_sha256")}
    # An already failing script can accept a new, denied quantity without losing a pass.
    reports = {}
    for case in whole_chat.CASES:
        if case.group != "reports":
            continue
        chat = Chat(candidate=make(factory, arm))
        observer_sessions.prepare(chat)
        turns, events = verbs_sessions.trace(chat, case.turns)
        replies = [t[0] for t in turns]
        if whole_chat.score(case, replies) != run["scripts"]["candidate"]["codes"][case.name]:
            raise ValueError("Changed script score during tracing")
        second = events[1] or {}
        reports[case.name] = dict(statement=case.turns[1], replies=replies,
                                  heard=second.get("heard"), history=second.get("lines"))
    return dict(public=result, scripts=run["scripts"], reports=reports)


def run():
    factory = items_sessions.Factory()
    header = {k: factory.header[k] for k in ("variants", "ledger", "lexicon", "default", "expressions",
                                             "torch", "python", "threads")}
    return dict(header=header, verbs=evaluate(factory, "verbs", verbs_reference, verbs_score.KEYS),
                initial_facts=evaluate(factory, "initial_facts", initial_facts_reference, initial_facts_score.KEYS),
                retention={arm: retention(factory, arm) for arm in ("items", "combined")})


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
