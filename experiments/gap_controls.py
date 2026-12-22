"""Position shortcuts and an intervention on a frozen owner reader for ADR 0055."""

from dataclasses import replace

from owned import ReportReading, _addressed
from report_vocabulary import Gap, unknown


class Position:
    def __init__(self, vocab, method):
        if method not in ("first", "last", "unique"):
            raise ValueError("Unknown position method")
        self.vocab, self.method = vocab, method

    def classify(self, turn):
        candidates = [i for i, w in enumerate(turn.tokens)
                      if not turn.capitals[i] and w.endswith("s") and unknown(turn, i, self.vocab)]
        if candidates and (len(candidates) == 1 or self.method != "unique"):
            return Gap(candidates[-1] if self.method == "last" else candidates[0])


class Probe:
    """Change one word, hold everything except the reporting attitude fixed."""

    def __init__(self, vocab, owner, pointer=None):
        self.vocab, self.owner, self.pointer = vocab, owner, pointer

    def verified(self, turn, i):
        for word, expected in (("says", False), ("thinks", True)):
            tokens = (*turn.tokens[:i], word, *turn.tokens[i+1:])
            reading = self.owner.classify(replace(turn, tokens=tokens))
            if (not isinstance(reading, ReportReading) or reading.tentative is not expected
                    or i in (reading.owner, reading.speaker, reading.number, reading.name, reading.unit)
                    or not _addressed(turn, reading, "")):
                return False
            if not expected:
                target = replace(reading, tentative=True, act="uncertain")
            elif reading != target:
                return False
        return True

    def classify(self, turn):
        if self.pointer is not None:
            guess = self.pointer.classify(turn)
            if (type(guess) is Gap and unknown(turn, guess.index, self.vocab)
                    and self.verified(turn, guess.index)):
                return guess
            return None
        result = None
        for i in range(len(turn.tokens)):
            if unknown(turn, i, self.vocab) and self.verified(turn, i):
                if result is not None:
                    return None
                result = Gap(i)
        return result
