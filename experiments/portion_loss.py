"""Opened regression probe for the whole recipe and a speaker's share.

See PORTION-LOSS.md. Only ordinary offline Chat sees the user messages.
All keys, supplied amounts and diagnostic votes stay outside its decisions.
"""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import product
import json
import re
from unittest.mock import patch

from owner_choice import plain
from owner_replay.observer_retention import exchanges
from quantity_literals import Problem, parse
import whole_chat


ORIGINAL = tuple(raw for raw, _ in exchanges(whole_chat.QUESTION)["recipe"])
RECIPE = ORIGINAL[0]
ASSIGN, QUESTION = ORIGINAL[-2:]
FOLLOW_UP = {"you": QUESTION.capitalize(), "I": "How many eggs will be needed for my cookies?"}
EDITS = (
    ("I meant 24 cookies instead of 64.", (24, 3, 12), 6),
    ("I meant 6 eggs instead of 3.", (64, 6, 12), 32),
    ("I meant 8 cookies instead of a dozen cookies.", (64, 3, 8), 24),
)


def allocations():
    """Swap the speakers at identical numeric positions, then reverse the amounts."""
    for marker, other, reverse in product((12, 4), (8, 16, 20, 24), (False, True)):
        a, b = (other, marker) if not reverse else (marker, other)
        yield marker, a, b, f"You get {a} cookies and I get {b} cookies."
        yield marker, b, a, f"I get {a} cookies and you get {b} cookies."


def revisions():
    for actor, n, revise in product(("you", "I"), (12, 8), (False, True)):
        lines = [RECIPE, f"Assume {actor} want {n} cookies"]
        if revise:
            lines.append(f"Actually, make that 24 cookies instead of {n}.")
        lines.append(FOLLOW_UP[actor])
        yield actor, 24 if revise else n, tuple(lines)


def mentions(reply, eggs):
    """A visible integer mention only. No inference about the meaning of the reply."""
    unit = "egg" if eggs == 1 else "eggs"
    return bool(re.search(rf"(?<![\w.,/+−-]){eggs} {unit}\b", reply))


@dataclass(frozen=True)
class Turn:
    reply: str
    basis: str
    problem: Problem | None
    source: str
    output: str
    share: tuple | None
    recent: int

    @property
    def batch(self):
        return self.problem, self.source, self.output


def capture(chat, lines):
    chat.reply("reset")
    if not whole_chat.cleared(chat) or chat.local or chat.scale.assist or chat.candidate is not None:
        raise ValueError("Expected a clean ordinary offline session")
    turns = []
    for line in lines:
        answer = chat.reply(line)
        p = chat.problems
        if chat.local or chat.scale.assist:
            raise ValueError("Unexpected assistance")
        turns.append(Turn(answer, chat.basis, p.problem, p.source, p.output, p.share, len(chat.recent)))
    return turns


def summarize(rows, baseline):
    """Count even transient state damage, including a change undone by the last turn."""
    totals = dict(sessions=len(rows), changed=0, divisor_changed=0, share_stored=0,
                  interim_digits=0, no_digits=0, same_as_empty=0, target_mentions=0)
    for turns, amount in rows:
        start, *later = turns
        final = later[-1].reply
        totals["changed"] += any(t.batch != start.batch for t in later)
        totals["divisor_changed"] += any(t.problem is not None and t.problem.program == start.problem.program
                                         and t.problem.text.values[2] != 12 for t in later)
        totals["share_stored"] += any(t.share is not None for t in later)
        totals["interim_digits"] += any(c.isdigit() for t in later[:-1] for c in t.reply)
        totals["no_digits"] += not any(c.isdigit() for c in final)
        totals["same_as_empty"] += final == baseline
        totals["target_mentions"] += mentions(final, amount//4)
    return totals


def replay(chat):
    inputs, traces = [], []

    def session(lines):
        turns = capture(chat, lines)
        if lines[0] == RECIPE:
            first = turns[0]
            p = first.problem
            if (not p or p.text.values != (64, 3, 12) or p.program != ("new", 0, 1, 2)
                    or p.target != 1 or first.source != "cookies" or first.output != "eggs"
                    or first.share or not mentions(first.reply, 16)):
                raise ValueError("Lost the opening recipe")
        inputs.append(lines)
        traces.append([asdict(t) for t in turns])
        return turns

    empty = session((QUESTION,))[0].reply
    original = session(ORIGINAL)
    problems = chat.problems
    if problems.status != "loaded" or len(problems.models) != 3 or len(problems.links) != 3:
        raise ValueError("Expected all three quantity readers and all three link readers")
    # Independent inspection, including voters skipped by short-circuit evaluation in Chat.
    prior, text = original[-3].problem, parse(ASSIGN)
    if prior is None or text is None or text.values != (12,):
        raise ValueError("Missing recipe or assignment for vote replay")
    whole, share = prior.compute()[0], prior.compute(12)[0]
    if (whole, share) != (16, 3):
        raise ValueError("Exact control failed")
    reads = [m.read(text, prior.text) for m in problems.models]
    links = [m.select(text, prior.text) for m in problems.links]
    story = dict(**summarize([(original, 12)], empty), turns=len(original),
                 recent_before_assignment=original[-3].recent,
                 whole=int(whole), supplied_share=int(share),
                 divisor_votes=reads.count((("edit", 2, 0), -1)), pass_links=links.count(("pass",)),
                 clarification=original[-2].reply.endswith("?"))

    groups = {"echo": [], "different": []}
    first = last = 0
    for marker, assistant, _, line in allocations():
        turns = session((RECIPE, line, QUESTION))
        groups["echo" if marker == 12 else "different"].append((turns, assistant))
        a, b = parse(line).values
        first += a == assistant
        last += b == assistant
    matched = {}
    for group, rows in groups.items():
        matched[group] = dict(assistant_first=summarize(rows[::2], empty),
                              user_first=summarize(rows[1::2], empty))
    controls = {actor: session((line,))[0].reply for actor, line in FOLLOW_UP.items()}
    revisions_by_actor = {"I": [], "you": []}
    for actor, amount, lines in revisions():
        revisions_by_actor[actor].append((session(lines), amount))
    correct_edits = 0
    for line, expected, eggs in EDITS:
        before, after = session((RECIPE, line))
        problem = replace(before.problem, text=replace(before.problem.text, values=expected))
        correct_edits += (after.batch == (problem, before.source, before.output)
                          and after.share is None and mentions(after.reply, eggs))
    weights = {f"{arm}-{seed}.pt" for arm in ("mixed", "links") for seed in (11, 23, 47)}
    hashes = {name: sha256((problems.directory/name).read_bytes()).hexdigest() for name in weights}
    return dict(profile=chat.profile, sessions=len(inputs), turns=sum(map(len, inputs)),
                inputs_sha256=whole_chat.digest(inputs), traces_sha256=whole_chat.digest(traces),
                weights_sha256=whole_chat.digest(hashes), votes_sha256=whole_chat.digest([reads, links]),
                original=story, matched=matched, position_control=dict(first=first, last=last),
                revisions={k: summarize(rows, controls[k]) for k, rows in revisions_by_actor.items()},
                recipe_edits=dict(correct=correct_edits, total=len(EDITS)))


def run():
    import torch
    from dialogue import Chat

    with (plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model")) as request):
        report = replay(Chat())
        request.assert_not_called()
        return report


if __name__ == "__main__":
    import torch

    torch.set_num_threads(1)
    print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
