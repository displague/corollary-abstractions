"""Recover legal alternatives only for colliding new-problem roles."""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations

import torch

import portion_chat as chat
import quantity_native as native
from quantity_native import reader


def conflict(scores, text):
    action, factor, divisor, *_ = scores
    d = int(divisor.argmax())-1
    return (len(text.values) >= 2 and reader.KINDS[int(action.argmax())] == "new"
            and d >= 0 and text.values[d] > 0 and d in factor.topk(2).indices.tolist())


def decide(scores, text, preserve=False):
    if not conflict(scores, text):
        return reader.Reader.decide(scores, text, None)
    action, factor, divisor, unit, _, _ = scores
    if (action == action.max()).sum() != 1:
        return reader.PASS, -1
    # Float32 just as in Reader.expression. Preserve abstention on tied maxima.
    addresses = range(len(text.values))
    plans = [(float(factor[i]+factor[j]+divisor[d+1]), i, j, d)
             for i, j in combinations(addresses, 2) for d in range(-1, len(text.values))
             if d not in (i, j) and (d == -1 or text.values[d] > 0)]
    plans.sort(reverse=True)
    score, i, j, d = plans[0]
    if preserve and d < 0:
        return reader.PASS, -1
    if (len(plans) > 1 and score == plans[1][0]) or unit[i] == unit[j]:
        return reader.PASS, -1
    return ("new", i, j, d), i if unit[i] > unit[j] else j


class Panel:
    """Wrap one qualified native reader, retaining the earlier edit policy."""
    def __init__(self, backend, stats, audit=False, preserve=False, rank=None):
        if type(backend) is not native.Native or len(backend.models) != 3:
            raise ValueError("Expected a qualified frozen native panel")
        self.original, self.stats, self.audit = backend, stats, audit
        self.preserve = preserve
        if rank is not None and not preserve:
            raise ValueError("Native ranking only preserves division")
        self.rank = rank

    def reference(self, text):
        return [tuple(t[0] for t in model(*reader.batch([(text, None)], model.vocab)))
                for model in self.original.models]

    @torch.inference_mode()
    def consensus(self, text, prior):
        if prior is not None:
            self.stats["delegated"] += 1
            return self.original.consensus(text, prior)
        if self.preserve and len(text.values) < 3:
            self.stats["short"] += 1
            return self.original.consensus(text, prior)
        self.stats["openings"] += 1
        try:
            raw = self.original.logits(text, None)
            close = any(native.close_call(row, text, None) for row in raw)
            scores = [row.split(native.LENGTHS) for row in torch.tensor(raw, dtype=torch.float32)]
        except (ValueError, OSError, native.c.ArgumentError, OverflowError):
            self.stats["failures"] += 1
            close = True
        votes = None
        if not close and self.rank is not None:
            votes = []
            for row, s in zip(raw, scores, strict=True):
                if conflict(s, text):
                    self.stats["ranked"] += 1
                    vote = self.rank(row, text.values)
                    if vote is None:
                        self.stats["near"] += 1
                        votes = None
                        break
                else:
                    vote = reader.Reader.decide(s, text, None)
                votes.append(vote)
        if votes is None and (close or any(conflict(s, text) for s in scores)):
            self.stats["reference"] += 1
            scores = self.reference(text)
        if votes is None:
            votes = [decide(s, text, self.preserve) for s in scores]
        conflicts = sum(conflict(s, text) for s in scores)
        result = reader.agree(votes)
        if conflicts:
            self.stats["collisions"] += 1
            self.stats["voters"] += conflicts
            self.stats["recovered"] += result[0] != reader.PASS
        if self.audit:
            if votes != [decide(s, text, self.preserve) for s in self.reference(text)]:
                raise ValueError("Changed reference decision")
            self.stats["audited"] += 1
        return result


@dataclass(frozen=True)
class Proposal:
    policy: object
    stats: Counter
    audit: bool = False
    preserve: bool = False
    rank: object = None


def factory(candidate=None):
    if not isinstance(candidate, Proposal):
        return chat.factory(candidate)
    session = chat.factory(candidate.policy)
    if session.profile != "reuse":
        raise ValueError("Expected model reuse across resets")
    original = session.problems.original
    original._models()
    original.native = Panel(original.native, candidate.stats, candidate.audit, candidate.preserve, candidate.rank)
    return session
