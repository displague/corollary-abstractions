"""Keep a proposal's authority separate from identifying its arguments."""
from dataclasses import replace
from time import perf_counter_ns

from . import items, items_sessions, observer_model, observer_vote, speech_fit, verbs


PINS = {
    "collapsed": "8c4d60af8a1e2f2c12a8b86988eb3dd74b6b94128e47c3f940422b4b6e73dbcb",
    "restored": "de5e5e6a3415908ff815384883d10079b382f50449506364da2f1a3f68d437f9",
    "alone": "507b80086fb843a7c0e4b45278a4e762681731f1222cc6c37e6a2c2af742012c"
}
ARMS = ("plain", "items", "always", "sparse", *speech_fit.ARMS, *verbs.SINGLES)


def load(name, directory=speech_fit.DIRECTORY):
    rows = speech_fit.examples(name)
    return observer_model.load_files(directory/name, f"speech_{name}.json", PINS[name], rows,
                                     speech_fit.source.vocabulary(rows), set(verbs.SINGLES),
                                     speech_fit.source.ROLES, speech_fit.ACTS)


def eligible(frame):
    return frame.act in ("other", "limit", "now") and frame.mine == 0 and frame.theirs == 0


class Decision:
    def __init__(self, original, condition):
        self.original = original
        self.condition = condition

    def __call__(self, tokens):
        frame = self.original(tokens)
        if not eligible(frame):
            return frame
        # The speech act only permits trying the item reader. That reader
        # still has to resolve the actual property and all four addresses.
        if self.condition(tokens):
            return replace(frame, act=frame.act if frame.act != "other" else "now")
        return replace(frame, act="other")


class Factory:
    def __init__(self):
        self.base = items_sessions.Factory()
        self.header = self.base.header
        self.panels = {}
        self.singles = {}
        times = {}
        for name in PINS:
            start = perf_counter_ns()
            fitted = observer_model.qualify_files(load(name))
            config = dict(acts=speech_fit.ACTS, reading=verbs.Frame)
            _, panel = observer_vote.qualify_panels(fitted, ("words",), **config)["words"]
            self.panels[name] = panel
            if name == "restored":
                self.singles = {k: observer_model.Panel([v.reference], **config) for k, v in fitted.items()}
            times[name] = (perf_counter_ns()-start)/1e6
        self.panel = self.panels["restored"]
        self.header.update(variants=dict(**items_sessions.PINS, speech=PINS), selected="restored",
                           speech_ms=times)

    def __call__(self, arm="restored", *, reference=False):
        base = self.base("reference" if reference else "items")
        if arm == "items":
            return base
        if arm == "always":
            def choose(tokens):
                return True
        elif arm == "sparse":
            def choose(tokens):
                return base.sparse.scores(tokens)[1] == "assert"
        else:
            panel = self.singles[arm] if arm in self.singles else self.panels[arm]
            if reference and arm in self.panels:
                panel = panel.reference

            def choose(tokens):
                return panel(tokens).act == "open"
        return items.Candidate(base, Decision(base.reader, choose), base.dictionary, base.counted)
