"""Capture the existing assembly replay with session-local observations.

The worker accepts only the same ordered message histories as system_worker.
No grading, labels, lexical interpretation or additional inference occurs here.
The original replies and legacy state rows remain available independently.
"""

from contextlib import ExitStack
from dataclasses import fields, is_dataclass
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

import system_worker as base


MISSING_EVIDENCE = [
    "No shared lesson-to-owner inference or proof in these assemblies.",
    "Vocabulary positions are reader token indices, not verified character spans.",
    "Decoded seed decisions and invoked assignment scores are observed; pre-decoder ties and uninvoked scorers have no proposal trace.",
    "Legacy word problems and fallback arithmetic do not expose a complete source-addressed chain.",
    "A null top-level component is unavailable; null fields and empty event lists record no state or event at that boundary.",
]


def primitive(value):
    """Copy only deterministic JSON values, preserving exact fractions and tuple keys."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, Fraction):
        return str(value)
    if is_dataclass(value):
        return {f.name: primitive(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, dict):
        if all(isinstance(k, str) for k in value):
            return {k: primitive(v) for k, v in sorted(value.items())}
        return sorted([[primitive(k), primitive(v)] for k, v in value.items()],
                      key=lambda pair: json.dumps(pair[0], sort_keys=True))
    if isinstance(value, (list, tuple)):
        return [primitive(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(map(primitive, value), key=lambda v: json.dumps(v, sort_keys=True))
    raise TypeError(f"Unrecordable state of type {type(value).__name__}")


def selected(obj, *names):
    return None if obj is None else {name: primitive(getattr(obj, name, None)) for name in names}


def snapshot(chat):
    """Read actual mutable conversational state without loading any reader."""
    p = chat.problems
    store = chat.concepts
    instances = store.instances if store else None
    words = instances.words if instances else None
    scale = chat.scale
    from scale_laws import ALIASES

    names = set(scale.library).union(*(law.inputs for law in scale.library.values()))
    fixed = {**ALIASES, **{name: name for name in names}}
    # Capture only session additions/changes to this immutable built-in vocabulary.
    lexicon = {k: v for k, v in scale.lexicon.items() if fixed.get(k) != v}
    missing = sorted(set(fixed).difference(scale.lexicon))
    episode = scale.episode
    return dict(
        chat=selected(chat, "recent", "basis", "comparison", "trip_factor", "path", "paths"),
        identity=primitive(vars(chat.identity)),
        rates=primitive(vars(chat.rates)),
        scenario=None if chat.scenario is None else primitive(vars(chat.scenario)),
        references=selected(chat.references, "last"),
        source=selected(chat.source, "active", "last"),
        vocabulary=selected(words, "entries", "last"),
        concepts=selected(store, "records", "active", "last", "pending"),
        relations=selected(store.relations if store else None, "rules", "inventory", "last", "claim"),
        instances=selected(instances, "facts", "disputes", "last", "pending_word"),
        scale=dict(**selected(scale, "last", "steps", "partial", "pending", "options",
                              "awaiting_withdrawal", "carry_proposal"),
                   lexicon=primitive(lexicon), missing_lexicon=missing,
                   episode=dict(names={k: ref.slot for k, ref in sorted(episode._names.items())},
                                events=[dict(kind=e.kind, slot=e.ref.slot, value=primitive(e.value))
                                        for e in episode.history], named=primitive(episode.named),
                                changes=primitive({ref.slot: value for ref, value in episode.changes.items()}),
                                slots=list(episode._slots))),
        problems=selected(p, "problem", "share", "source", "output", "shares", "focus", "turn",
                          "addresses", "claim"),
        frame=primitive(getattr(p, "frame", None)),
        candidate=selected(chat.candidate, "history", "previous", "unanswered", "trace", "decision", "link"),
    )


def reset_residue(state):
    """Every captured session field has an empty value after reset."""
    residue = []
    for component, values in state.items():
        if values is None:
            continue
        for name, value in values.items():
            if component == "scale" and name == "episode":
                if any(value.values()):
                    residue.append("scale.episode")
            elif value:
                residue.append(f"{component}.{name}")
    return residue


def capture_reset(session, reset=base.reset):
    before = snapshot(session)
    elapsed = reset(session)
    after = snapshot(session)
    for name in before:
        if name != "scenario" and (before[name] is None) != (after[name] is None):
            raise ValueError(f"Lesson reset changed available component: {name}")
    residue = reset_residue(after)
    if residue:
        raise ValueError("Lesson reset left session state: " + ", ".join(residue))
    return elapsed, dict(before=before, after=after, cleared=True)


def replay(session, histories, capture):
    """Observe the unchanged replay driver at its reply and reset boundaries."""
    original_reply = session.reply
    original_reset = base.reset
    histories = list(histories)
    resets, turns, reply_ns = [], [], []
    active_events = None
    resetting = False

    def record(kind, **data):
        if active_events is not None:
            active_events.append(dict(kind=kind, **primitive(data)))

    def reply(text):
        nonlocal active_events
        if resetting:
            return original_reply(text)
        active_events = []
        start = perf_counter_ns()
        answer = original_reply(text)
        elapsed = perf_counter_ns() - start
        turns[-1].append(dict(state=snapshot(session), events=active_events))
        reply_ns[-1].append(elapsed)
        active_events = None
        return answer

    def reset(chat):
        nonlocal resetting
        resetting = True
        try:
            elapsed, evidence = capture_reset(chat, original_reset)
        finally:
            resetting = False
        resets.append(evidence)
        turns.append([])
        reply_ns.append([])
        return elapsed

    with ExitStack() as patches:
        patches.enter_context(patch.object(session, "reply", reply))
        patches.enter_context(patch.object(base, "reset", reset))
        store = session.concepts
        words = store.instances.words if store and store.instances else None
        if words is not None:
            cls = type(words)
            consider = cls.consider
            lookup = cls.lookup

            def observe_lesson(self, turn, text, store):
                before = self.entries.copy()
                answer = consider(self, turn, text, store)
                record("lesson", input=turn, proposal=self.last,
                       accepted={k: v for k, v in self.entries.items() if before.get(k) != v})
                return answer

            def observe_lookup(self, turn):
                query, match = lookup(self, turn)
                record("lesson_lookup", input=turn, output=query, match=match)
                return query, match

            patches.enter_context(patch.object(cls, "consider", observe_lesson))
            patches.enter_context(patch.object(cls, "lookup", observe_lookup))

        cls = type(session.problems)
        if hasattr(cls, "process"):
            process = cls.process
            frame_cls = type(session.problems.frame)
            proposed = frame_cls.proposed

            def observe_proposed(self, line, decision, turn):
                result = proposed(self, line, decision, turn)
                record("frame_proposal", turn=turn, decision=decision, result=result)
                return result

            def observe_process(self, line, decision):
                answer = process(self, line, decision)
                record("deferred", input=line, decision=decision, handled=answer is not None)
                return answer

            patches.enter_context(patch.object(cls, "process", observe_process))
            patches.enter_context(patch.object(frame_cls, "proposed", observe_proposed))

            # Observe only the decoders that the original path actually invokes.
            # No call is made to any specialist bypassed by the action gate.
            import deferred_reader
            import role_mask
            import assignment_reader
            decode = deferred_reader.decode
            mask_decision = role_mask.decision
            assignment_decision = assignment_reader.decision

            def observe_decode(line, action, tags):
                result = decode(line, action, tags)
                record("deferred_decode", action=action, tags=tags, decision=result)
                return result

            def observe_mask(*args, **kwargs):
                result = mask_decision(*args, **kwargs)
                record("masked_decision", decision=result)
                return result

            def observe_assignment(line, scores):
                result = assignment_decision(line, scores)
                record("assignment_decision", scores=scores.tolist(), decision=result)
                return result

            patches.enter_context(patch.object(deferred_reader, "decode", observe_decode))
            patches.enter_context(patch.object(role_mask, "decision", observe_mask))
            patches.enter_context(patch.object(assignment_reader, "decision", observe_assignment))
        if hasattr(cls, "read"):
            read = cls.read

            def observe_read(self, raw, policy):
                seq, decision = read(self, raw, policy)
                record("portion", input=seq, decision=decision, addresses=self.addresses)
                return seq, decision

            patches.enter_context(patch.object(cls, "read", observe_read))

        # base.replay is patched by run; its original driver is passed separately.
        results = capture["driver"](session, histories)

    if (len(resets) != len(histories)+1 or turns[-1] or reply_ns[-1]
            or any(len(observed) != len(lines) for observed, lines in zip(turns[:-1], histories, strict=True))):
        raise ValueError("Incomplete lesson reset or turn capture")
    capture["lesson_trace"] = [dict(reset=r, turns=t) for r, t in zip(resets[:-1], turns[:-1], strict=True)]
    capture["final_reset"] = resets[-1]
    # These clocks still include event hooks. Use a separate unobserved run
    # for the performance comparison, including the peak working set.
    return [(elapsed, ns, answers, states) for (elapsed, _, answers, states), ns
            in zip(results, reply_ns[:-1], strict=True)]


def run(name, histories):
    import assignment_worker
    import revision_worker

    worker = (assignment_worker if name in assignment_worker.PROFILES else
              revision_worker if name in revision_worker.PROFILES else base)
    capture = {"driver": base.replay}
    with patch.object(base, "replay", lambda session, rows: replay(session, rows, capture)):
        result = worker.run(name, histories)
    result.update(lesson_trace=capture["lesson_trace"], final_reset=capture["final_reset"],
                  missing_evidence=MISSING_EVIDENCE)
    return result


if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    os.environ["HF_HUB_OFFLINE"] = "1"
    print(json.dumps(run(sys.argv[1], json.load(sys.stdin)), allow_nan=False))
