"""Frozen item pointers, shared by the standalone scorer and the Chat study."""
from . import balanced_fit as study, counted_panels, observer_model, observer_vote


PINS = {
    "project": "ae4d49593a36399a18565a1a98222e7bf87114285acbf49cdb508d7367032ac9",
    "joint": "bcded715c8b6cfd6ee5471a02c84c0864eddb404ff5906bf4346c33ef1cf5c28",
}


def load(name, directory=study.DIRECTORY):
    rows, _ = study.fit.examples(study.SOURCES[name])
    return observer_model.load_files(directory/name, f"balanced_{name}.json", PINS[name],
                                     rows, study.fit.vocabulary(), {f"words-{s}" for s in study.learn.SEEDS},
                                     study.fit.ROLES, study.fit.ACTS)


def readers(name):
    fitted = observer_model.qualify_files(load(name))
    options = dict(acts=study.fit.ACTS, reading=counted_panels.Roles)
    _, panel = observer_vote.qualify_panels(fitted, ("words",), **options)["words"]
    return panel, {k: observer_model.Panel([v.reference], **options) for k, v in fitted.items()}
