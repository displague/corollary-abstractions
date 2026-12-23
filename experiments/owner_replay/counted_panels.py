"""Only the fixed counted-item reader rosters are eligible for comparison."""
from dataclasses import dataclass

from . import counted_fit as fit, observer_model, observer_vote, scope_native, scope_fit


PINS = {
    "project": "b079413e43958f56145dff3ef04fe59cc485e8ab6ed0b0e3f6ceea45265366b0",
    "ewt": "b86047da34807552cbc6dced8868a303415bb20310af1d1e2db7b2793cc0437b",
    "joint": "ce12ecce0118dab2c626c5079e61e325f7af80bca8a04a32213d4a9a39626346",
    "modified": "6abe79a5fb927d2d0990e51658f4ff6d72d842c9a9c4b1f07eff5177a32f78a4",
}


@dataclass(frozen=True)
class Roles:
    kind: str | None = None
    owner: int | None = None
    box: int | None = None
    item: int | None = None
    n: int | None = None


FOLLOWUP_PIN = "0e7b0f7891d440816d8fdbe7d3b6266622cee4a7f35a14d21139e6478b407a8b"


def load(name, directory=fit.DIRECTORY):
    pin = FOLLOWUP_PIN if name == fit.FOLLOWUP else PINS[name]
    rows, _ = fit.examples(name)
    return observer_model.load_files(directory/name, f"counted_{name}.json", pin, rows,
                                     fit.vocabulary(), {f"words-{s}" for s in fit.learn.SEEDS},
                                     fit.ROLES, fit.ACTS)


def readers(*, followup=False):
    scope = scope_native.load_all()
    _, prior = observer_vote.qualify_panels(scope, ("words",), acts=scope_fit.LABELS, reading=Roles)["words"]
    panels = {"scope": prior}
    for name in (*fit.ARMS, fit.FOLLOWUP) if followup else fit.ARMS:
        fitted = observer_model.qualify_files(load(name))
        _, fused = observer_vote.qualify_panels(fitted, ("words",), acts=fit.ACTS, reading=Roles)["words"]
        panels[name] = fused
        for key, single in fitted.items():
            panels[name+"-"+key.split("-")[1]] = observer_model.Panel([single.reference], acts=fit.ACTS,
                                                                      reading=Roles)
    return panels
