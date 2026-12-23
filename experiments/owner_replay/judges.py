"""Learn the location of the speaker and verb, then consult the external lexicon."""
from dataclasses import dataclass
from time import perf_counter_ns

from . import items, items_sessions, judges_fit as fit, lexical, observer_model, observer_vote, speech, verbs


PINS = {
    "extended": "4614e0cd6d3589a8f2a7f7107a008ef54bfb298697beb05fcb4b96684f112bd1",
    "joint": "0f192e80eeb1d97f674fa4499b60cda5bb2f9b94a829049bf3b770c916155887",
    "pointed": "bc4ff7f1f14165ff38122be137e5dadfda4b2cd8412815adcb1f0d13af43ac33"
}
SELECTED = "pointed"
SWAPS = {"removed": "absent", "permuted": "shuffled"}
ARMS = (*lexical.CONTROLS, lexical.SELECTED, *PINS, *SWAPS, *verbs.SINGLES)
PANELS = ("restored", lexical.SELECTED, *PINS)
VARIANTS = dict(**items_sessions.PINS, restored=speech.PINS["restored"],
                grounded=lexical.PINS["grounded"], judges=PINS)


@dataclass(frozen=True)
class Reading:
    act: str | None
    owner: int | None
    box: int | None
    speaker: int | None
    predicate: int | None


def permits(frame, tokens, dictionary, method="minilm"):
    if frame.act != "judgment":
        return frame.act == "open"
    if frame.speaker != 0 or not frame.predicate or not 1 <= frame.predicate <= len(tokens):
        return False
    word = tokens[frame.predicate-1].casefold()
    value = dictionary.score(word, method)
    return value is not None and value > 0


def load(arm, dictionary, directory=fit.DIRECTORY):
    vocab = fit.lex.Vocabulary(dictionary, fit.method(arm))
    return observer_model.load_files(directory/arm, f"judges_{arm}.json", PINS[arm],
                                     fit.examples(arm), vocab, set(verbs.SINGLES),
                                     fit.speech_fit.source.ROLES, fit.ACTS)


class Factory(speech.Factory):
    arms = ARMS
    selected = SELECTED

    def __init__(self):
        self.base = items_sessions.Factory()
        self.header = dict(self.base.header, variants=VARIANTS, selected=SELECTED)
        self.dictionary = self.base.joint.dictionary
        self.panels = {}
        elapsed = {}
        config = dict(acts=fit.ACTS, reading=Reading)
        for arm in PANELS:
            start = perf_counter_ns()
            if arm == "restored":
                models = speech.load(arm)
            elif arm == lexical.SELECTED:
                models = lexical.load(arm, self.dictionary)
            else:
                models = load(arm, self.dictionary)
            settings = config if arm in PINS else lexical.CONFIG
            _, panel = observer_vote.qualify_fits(models, ("words",), **settings)["words"]
            self.panels[arm] = panel
            elapsed[arm] = (perf_counter_ns()-start)/1e6
        self.header["qualification_ms"] = elapsed
        self.panel = self.panels[SELECTED]
        self.singles = {name: observer_model.Panel([model], **config)
                        for name, model in zip(verbs.SINGLES, self.panel.reference.models, strict=True)}

    def choose(self, arm, tokens, *, reference=False):
        name = SELECTED if arm in SWAPS else arm
        panel = self.singles[name] if name in self.singles else self.panels[name]
        if reference and name in self.panels:
            panel = panel.reference
        return permits(panel(tokens), tokens, self.dictionary, SWAPS.get(arm, "minilm"))

    def decide(self, tokens):
        joint = self.base.joint
        return dict(items=joint.panel(tokens).act in ("now", "limit"), always=True,
                    sparse=joint.prior.sparse.scores(tokens)[1] == "assert",
                    **{k: self.choose(k, tokens) for k in ARMS[4:]})

    def __call__(self, arm=SELECTED, *, reference=False):
        if arm in lexical.CONTROLS or arm == lexical.SELECTED:
            return super().__call__(arm, reference=reference)
        if arm not in ARMS:
            raise ValueError("Unknown speaker treatment")
        base = self.base("reference" if reference else "items")

        def choose(tokens):
            return self.choose(arm, tokens, reference=reference)

        return items.Candidate(base, speech.Decision(base.reader, choose),
                               self.dictionary, base.counted)
