"""External features for admission to exact memory, never supplied addresses."""
from time import perf_counter_ns

from . import items_sessions, lexical_fit as fit, observer_model, observer_vote, speech, verbs


PINS = {
    "basic": "950fc37809c0044456372e94aa33d9c2e8d6cd665224b8d068749e46cfbc6f01",
    "noise": "025b62c1758d690da77ee3062ce12829362728031a9ba872cd6f31db6f19ead1",
    "signed": "646b5be7f5f4d076a6ec096af1091910973e9e234e0166443baf6a368efe89af",
    "pairs": "83011d98e38e13db768b620e6bdd2f66b309f55081c9a55e01dd824496a9d259",
    "scrambled": "c9daa215a7c3c2fb7d785e2333926946c0689f923c0647ae0a22d8c42efd8322",
    "grounded": "ef0d1c7bc568f9d42ab308b8068d7de2c6fac8a5f71f7b06d0b6d6eff5e0560b"
}
SELECTED = "grounded"
CONTROLS = ("plain", "items", "always", "sparse", "restored")
ARMS = (*CONTROLS, *PINS, *fit.SWAPS, *verbs.SINGLES)
PANELS = ("restored", *PINS, *fit.SWAPS)
CONFIG = dict(acts=fit.speech.ACTS, reading=verbs.Frame)
VARIANTS = dict(**items_sessions.PINS, restored=speech.PINS["restored"], lexical=PINS)


def load(name, dictionary, directory=fit.DIRECTORY):
    swap = name in fit.SWAPS
    arm = SELECTED if swap else name
    lookup = fit.SWAPS[name] if swap else fit.METHODS[arm]
    vocab = fit.Vocabulary(dictionary, lookup)
    return observer_model.load_files(directory/arm, f"lexical_{arm}.json", PINS[arm],
                                     fit.examples(arm), vocab, set(verbs.SINGLES),
                                     fit.speech.source.ROLES, fit.speech.ACTS)


class Factory(speech.Factory):
    arms = ARMS
    selected = SELECTED

    def __init__(self):
        self.base = items_sessions.Factory()
        self.header = dict(self.base.header, variants=VARIANTS, selected=SELECTED)
        self.panels = {}
        elapsed = {}
        for arm in PANELS:
            start = perf_counter_ns()
            models = (speech.load(arm) if arm == "restored"
                      else load(arm, self.base.joint.dictionary))
            _, panel = observer_vote.qualify_fits(models, ("words",), **CONFIG)["words"]
            self.panels[arm] = panel
            elapsed[arm] = (perf_counter_ns()-start)/1e6
        self.header["qualification_ms"] = elapsed
        self.panel = self.panels[SELECTED]
        self.singles = {name: observer_model.Panel([model], **CONFIG)
                        for name, model in zip(verbs.SINGLES, self.panel.reference.models, strict=True)}

    def __call__(self, arm=SELECTED, *, reference=False):
        return super().__call__(arm, reference=reference)

    def decide(self, tokens):
        from . import speech_loss
        return speech_loss.decide(self, tokens)
