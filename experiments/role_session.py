"""Shadow the offline Chat with a unanimous three-reader role proposal.

Run python -B experiments/role_session.py after provisioning the archives,
default weights and all role fits. Predict a gain on SVAMP, at least one
new wrong number in place of an unscored reply, unchanged formal tasks,
a changed script and a slower median. Keep every failure and abstention.
No default selection, task hint, learned update or user memory is added.
"""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

if __package__:
    from . import public_chat as public
    from .operation_program import Program, Python
    from .quantity_literals import parse
else:
    import public_chat as public
    from operation_program import Program, Python
    from quantity_literals import parse


HERE = Path(__file__).resolve().parent
FALLBACK = "I'm not sure how to answer that yet."
ARMS = ("default", "candidate")


class Candidate:
    """A single stateless proposal at Chat's existing candidate slot."""

    def __init__(self, models):
        self.models = tuple(models)
        if len(self.models) != 3 or len({id(m) for m in self.models}) != 3:
            raise ValueError("Need three independent role readers")

    def reset(self):
        pass

    def reply(self, raw):
        votes = [m.infer(raw) for m in self.models]
        if all(v == "missing" and p is None for v, p in votes):
            return "MISSING", "All three readers judged the information insufficient."
        if any(type(v) is not int or p is None for v, p in votes):
            return None
        value, program = votes[0]
        if any(v != value or p != program for v, p in votes[1:]):
            return None
        # Independent check against the literal mentions in the submitted text.
        text = parse(raw)
        plan = Program.decode(program)
        if text is None or plan.execute(text.values, Python) != value:
            raise ValueError("Agreement disagrees with execution")
        return (str(value), f"All three readers chose {plan.op.name.lower()} on quantities "
                f"{plan.left+1} and {plan.right+1} in mention order.")


def _digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Reply:
    answer: str
    status: str
    ms: float


def _reply(chat, raw, target, suite):
    chat.reply("reset")
    if not suite.cleared(chat) or chat.local or chat.scale.assist:
        raise ValueError("Public case did not start from a clean offline chat")
    answer, ns = suite.turn(chat, raw)
    value = public.extract(answer)
    status = "unscored" if value is None else "correct" if value == target else "wrong"
    return Reply(answer, status, ns/1e6)


def _profile(rows):
    records = [(r.status, r.ms) for r in rows]
    digest = sha256()
    for row in rows:
        digest.update(json.dumps([row.answer, False, row.status]).encode()+b"\n")
    summary = public.summary(records)
    return dict(**summary, seconds=round(sum(r.ms for r in rows)/1000, 5),
                coverage=(summary["correct"] + summary["wrong"])/len(rows),
                fallbacks=sum(r.answer.startswith(FALLBACK) for r in rows),
                missing=sum(r.answer == "MISSING" for r in rows), outputs_sha256=digest.hexdigest())


def compare(pairs):
    """MISSING stays unscored against the numeric and Boolean public tasks."""
    if not pairs:
        raise ValueError("Empty comparison")
    old, new = zip(*pairs, strict=True)
    changes = [(i, a.answer, b.answer) for i, (a, b) in enumerate(pairs) if a.answer != b.answer]
    fallback = [b for a, b in pairs if a.answer.startswith(FALLBACK) and a.answer != b.answer]
    return dict(total=len(pairs), default=_profile(old), candidate=_profile(new),
                changed=len(changes), changes_sha256=_digest(changes),
                gains=sum(a.status != "correct" and b.status == "correct" for a, b in pairs),
                losses=sum(a.status == "correct" and b.status != "correct" for a, b in pairs),
                unscored_to_correct=sum(a.status == "unscored" and b.status == "correct" for a, b in pairs),
                unscored_to_wrong=sum(a.status == "unscored" and b.status == "wrong" for a, b in pairs),
                unscored_to_wrong_number=sum(a.status == "unscored" and b.status == "wrong"
                                              and type(public.extract(b.answer)) is not str for a, b in pairs),
                fallback_changes=_profile(fallback) if fallback else None)


def _scripts(factory, candidate, suite):
    """Repeat the established script scoring and capture reply changes separately."""
    observed = []

    def build(profile):
        chat = factory(candidate=candidate)
        if chat.profile != profile or chat.local or chat.scale.assist:
            raise ValueError("Unexpected session profile")
        # exercise creates a fresh chat per script, then additional toggle and
        # cookie checks. Only the first 16 histories enter the paired counts.
        if len(observed) < len(suite.CASES):
            replies = []
            observed.append(replies)
            original = chat.reply

            def capture(text):
                answer = original(text)
                replies.append(answer)
                return answer

            chat.reply = capture
        return chat

    result = suite.exercise("reuse", factory=build)
    for case, answers in zip(suite.CASES, observed, strict=True):
        if len(case.turns) != len(answers) or suite.score(case, answers) != result["codes"][case.name]:
            raise ValueError("Incomplete script replay")
    data = {k: result[k] for k in ("codes", "trace", "changed_capacity", "reset_failures", "local_toggle")}
    data.update(complete=sum(suite.complete(c) for c in data["codes"].values()), replies_sha256=_digest(observed))
    return data, observed


def retention(factory, candidate, suite):
    suite.validate_cases(suite.CASES)
    old, a = _scripts(factory, None, suite)
    new, b = _scripts(factory, candidate, suite)
    changed, lost, gained = {}, [], []
    fallbacks = 0
    for case, before, after in zip(suite.CASES, a, b, strict=True):
        name = case.name
        indices = [i for i, (x, y) in enumerate(zip(before, after, strict=True)) if x != y]
        if indices:
            changed[name] = indices
            fallbacks += sum(before[i].startswith(FALLBACK) for i in indices)
        passed, now = [suite.complete(d["codes"][name]) for d in (old, new)]
        if passed and not now:
            lost.append(name)
        if now and not passed:
            gained.append(name)
    return dict(total=len(a), turns=sum(map(len, a)), changed=changed, changed_turns=sum(map(len, changed.values())),
                changed_fallbacks=fallbacks, gained=gained, lost=lost, same_trace=old["trace"] == new["trace"],
                default=old, candidate=new)


def _run(candidate, factory, suite):
    prior = json.loads((public.WEIGHTS/"public_default.json").read_bytes())
    if public.files("default") != prior["checkpoints"]:
        raise ValueError("Changed default checkpoints")
    start = perf_counter_ns()
    chats = (factory(), factory(candidate=candidate))
    for chat in chats:
        chat._load()
        chat.problems._models()
        if chat.profile != "reuse" or chat.reader != "loaded" or chat.problems.status != "loaded":
            raise ValueError("Missing default readers or wrong profile")
        chat.reply(suite.QUESTION)
    setup_ms = round((perf_counter_ns()-start)/1e6, 4)
    tasks, overall = {}, []
    for task, (_, count, pin) in public.PINS.items():
        pairs = []
        for i, (raw, gold) in enumerate(public.cases(task)):
            # Alternate execution order, always store default first.
            order = chats if i % 2 == 0 else chats[::-1]
            pair = tuple(_reply(c, raw, gold, suite) for c in order)
            pairs.append(pair if i % 2 == 0 else pair[::-1])
        if len(pairs) != count:
            raise ValueError("Incomplete public task")
        tasks[task] = dict(**compare(pairs), source=pin)
        overall.extend(pairs)
    scripts = retention(factory, candidate, suite)
    if len(tasks) != 4 or len(overall) != 1750 or scripts["total"] != 16:
        raise ValueError("Incomplete chat comparison")
    return dict(tasks=tasks, overall=compare(overall), scripts=scripts, setup_ms=setup_ms,
                quantity_native={k: c.problems.native is not None for k, c in zip(ARMS, chats, strict=True)},
                default_sha256=_digest(prior["checkpoints"]))


def measure(models):
    """Compare any three frozen infer(raw) readers without changing the live profile."""
    import torch
    with (patch.object(sys, "path", [str(HERE), *sys.path]), torch.inference_mode(),
          patch("socket.socket.connect", side_effect=AssertionError("network")) as dial,
          patch("socket.socket.connect_ex", side_effect=AssertionError("network")) as dial_ex):
        from dialogue import Chat
        import expression_engine
        import whole_chat
        result = _run(Candidate(models), Chat, whole_chat)
        result.update(expressions=expression_engine.backend(), threads=torch.get_num_threads(),
                      torch=str(torch.__version__), python=sys.version.split()[0])
        dial.assert_not_called()
        dial_ex.assert_not_called()
        return result


def main():
    import role_trial
    import torch
    torch.set_num_threads(1)
    start = perf_counter_ns()
    files = role_trial.verify()
    keys = ["linked-11", "linked-23", "linked-47"]
    models = [role_trial.roles.load(files[k][0].read_bytes(), k, files[k][1]) for k in keys]
    elapsed = round((perf_counter_ns()-start)/1e6, 4)
    print(json.dumps(dict(**measure(models), manifest=role_trial.MANIFEST,
                          seeds=keys, verify_and_load_ms=elapsed), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
