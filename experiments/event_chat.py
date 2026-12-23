"""Replace person tags only across turns. Keep the ordinary Chat fallback."""
from dataclasses import dataclass, replace
from time import perf_counter_ns

import event_reader as model
from event_roles import ACCEPT, Position, assess, form, tokens, quantity_sentence, restore
from participant_lexicon import _regular
import role_features
import typed_replay as previous
from typed_replay import typed


ARMS = ("frozen", "first", "syntax", "lower", "joint", "unbound", "person", "literal",
        "torch", "original", "shared", "typed", "native")
BACKENDS = ("original", "shared", "typed", "native")
FOLLOWUP = ("sentence", "forms", "both", "generated")


@dataclass(frozen=True)
class Method:
    name: str
    base: object
    read: object
    forms: dict


def build(name, base, dll, lemmas):
    if name not in ARMS:
        raise ValueError("Unknown role arm")
    library = None if name == "torch" else dll
    if name == "frozen":
        return Method(name, base, None, {})
    if name == "first":
        read = Position()
    else:
        read = model.build(name if name in model.fit.ARMS else "joint", library)
    panel = base.arithmetic
    if name == "shared":
        panel = role_features.share(panel)
    elif name == "typed":
        panel = role_features.share(panel, explicit=True)
    elif name not in ("original", "torch"):
        panel = role_features.qualify(panel, dll)
    return Method(name, replace(base, arithmetic=panel), read, {} if name == "literal" else lemmas)


def methods(library):
    begin = perf_counter_ns()
    base, _ = previous.build("words")
    cpu, _ = previous.build("torch")
    middle = perf_counter_ns()
    lemmas = model.fit.mention_ewt.verb_forms()
    after = perf_counter_ns()
    arms = {name: build(name, cpu if name == "torch" else base, library, lemmas) for name in ARMS}
    return arms, dict(frozen_ms=(middle-begin)/1e6, lookup_ms=(after-middle)/1e6,
                      variants_ms=(perf_counter_ns()-after)/1e6)


def comparisons(arms):
    return {k: replace(arms["syntax" if k == "generated" else "joint"], name=k) for k in FOLLOWUP}


class Attempt(typed.Attempt):
    def __init__(self, method):
        self.method = method
        super().__init__(method.base)

    def reset(self):
        super().reset()
        self.link = None

    def request(self, words, start, text):
        if not start:
            return super().request(words, start, text)
        # Keep the earlier eligibility and category proposal. Let the
        # independent person and action readings decide the cross-turn link.
        request = typed.roles(words, self.policy.decisions, start, check=False)
        if request is None:
            return None
        # The two independent prefix tokens each consume a slot on
        # their own turn. The earlier reader accepts 96 tokens combined.
        source = tokens(self.previous)
        query = tokens(text[len(self.previous)+1:])
        raw = source+query
        if len(source) != start or tuple(w.lower() for w in raw) != words:
            return None
        method = self.method
        span = quantity_sentence(source) if method.name in ("sentence", "both", "generated") else (0, start)
        a = restore(method.read(source[slice(*span)], False), span[0])
        q = method.read(query, True)
        verdict = assess(source, query, a, q, method.forms,
                         action=method.name != "person", identity=method.name != "unbound")
        if method.name in ("forms", "both", "generated") and verdict == "other action":
            left, right = form(source, a.verb), form(query, q.verb)
            if left in _regular(right) or right in _regular(left):
                verdict = "regular"
        self.link = dict(start=start, source=vars(a), query=vars(q), decision=verdict,
                         verbs=[form(source, a.verb), form(query, q.verb)])
        if method.name in FOLLOWUP:
            self.link["span"] = span
        if verdict not in ACCEPT:
            return None
        return dict(request, people=[a.person, start+q.person if q.person is not None else None],
                    event=self.link)

    def propose(self, raw, text, start):
        answer = super().propose(raw, text, start)
        if answer and self.link and self.link["decision"] in ("literal", "lemma", "regular"):
            left, right = self.link["verbs"]
            basis = {"literal": "identical spelling", "lemma": "a shared English Web Treebank lemma",
                     "regular": "a possible regular inflection"}[self.link["decision"]]
            return answer[0], answer[1]+f' I linked “{left}” to “{right}” by {basis}.'
        return answer


class Trial(typed.source.Trial):
    def __init__(self, method):
        typed.source.Chat.__init__(self, candidate=Attempt(method))


def factory(candidate=None):
    if candidate is None:
        return typed.factory()
    return typed.factory(candidate.base) if candidate.name == "frozen" else Trial(candidate)
