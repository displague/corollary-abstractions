"""One replacement at the proportional memory boundary of the offline session."""
from dataclasses import replace

import deferred_chat as prior
from deferred_reader import WORD, scan, vote
import grounded_edit
from revision_state import Record, named, supported


class Problems(prior.Problems):
    frame = Record()

    def interrupt(self):
        super().interrupt()
        self.frame = Record()

    def clarify(self, target=None):
        if self.frame.rate_issue:
            left, right = self.frame.units
            return (f"What's the current rate between {left} and {right}?",
                    f"I couldn't verify the rate in message {self.frame.rate_issue}. "
                    "I'll wait for both quantities before using it again.")
        if target and target in dict(self.frame.issues):
            who = prior.person(target)
            return (f"What amount and unit should I use for {who} share?",
                    f"I couldn't establish {who} amount in message {dict(self.frame.issues)[target]}.")
        if not self.frame.history:
            return super().clarify()
        return ("Whose amount should I use, and in which unit?",
                "I need a clear link between the person, the amount and the rate.")

    def reply(self, raw, **kwargs):
        self.claim = None
        if self.original.problem is None:
            line = scan(raw, self.frame.units)
            if line and (self.frame.history or len(line.numbers) >= 2):
                read = self.session.interpret(self.session.pointers, line, self.session.constrained)
                self.session.path["deferred"] = read.kind
                answer = self.process(line, read)
                if answer:
                    return answer
            elif not line and self.frame.history:
                words = [m[0].casefold() for m in WORD.finditer(raw)]
                owners = {"name:"+w for w in words}.intersection(dict(self.frame.observations))
                if owners or set(words).intersection(self.frame.units):
                    self.frame = self.frame.dispute(self.turn, words, owners, rate=not owners)
                    return self.clarify()
        answer = grounded_edit.Problems.reply(self, raw, **kwargs)
        if self.original.problem is not None:
            self.frame = Record()
        return answer

    def process(self, line, read):
        known = set(self.frame.units).intersection(line.words)
        names = named(line)
        if read.kind == "ask" and known:
            if not supported(read.target, names) or self.frame.rate_issue or read.target in dict(self.frame.issues):
                return self.clarify(read.target)
            reply = super().process(line, read)
            if self.claim:
                claim = self.claim
                # Store role-specific addresses even when two values coincide.
                self.frame = replace(self.frame, proof=tuple((a.turn, a.position) for a in
                                     (claim.amount, claim.output, claim.divisor)))
            return reply

        before = self.frame
        answer = super().process(line, read)
        if not before.history or self.frame is not before:
            return answer
        linked = known or names.intersection(dict(before.observations))
        bare = line.numbers and line.numbers[-1].index == len(line.words)-1
        if ((linked and (line.numbers or not self.session.request(line.raw)))
                or bare or read.kind in ("revise", "replace_pair")):
            self.frame = before.dispute(self.turn, line.words, names,
                                        rate=read.kind == "replace_pair" or (not names and not line.numbers))
            return self.clarify(next(iter(names)) if len(names) == 1 else None)
        if known and self.session.request(line.raw):
            return self.clarify(next(iter(names)) if len(names) == 1 else None)
        return answer


class Trial(prior.Trial):
    interpret = staticmethod(vote)

    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems.original, self)

    def reply(self, text):
        p = self.problems
        if p.frame.proof:
            p.frame = replace(p.frame, proof=())
        return super().reply(text)

    def _proposal(self, raw):
        # The generic arithmetic fallback can rank old numbers, but supplies
        # no owner or rate-version witness. Restrict it to the current turn
        # when those witnesses are needed. Do not erase the conversation.
        if self.recent:
            line = scan(raw, self.problems.frame.units)
            if self.problems.frame.history or (line and line.names):
                self.candidate.history = ()
                self.candidate.previous = None
                self.path["current_only"] = True
        return super()._proposal(raw)
