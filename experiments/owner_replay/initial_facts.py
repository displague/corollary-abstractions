"""Load measured variants with exactly the same conversation state and dictionary."""
from time import perf_counter_ns

from . import observer_model as model, observer_vote as vote, opening_fit, verbs, verbs_sessions as previous


PINS = {
    "context": "97c6d037b7cca7f04163cb1454490d80adc4578f6863053de12f48a5672e530a",
    "modifiers": "bb11098ce4d4cf7838d25f1e5299192795cc6100a83155f6726c0ac768e5c13d",
    "joint": "3c599ebe418b5c68737a2aae0b98b4d0a9029f7e2a5f713d005c053e88804140",
}
ARMS = ("plain", "observer", "original", *PINS, "absent", "shuffled", "other", "sparse", *verbs.SINGLES)


def load(name, directory=opening_fit.DIRECTORY):
    rows = list(verbs.fit.examples())
    return model.load_files(directory/name, f"opening_{name}.json", PINS[name], rows, verbs.fit.vocabulary(rows),
                            set(verbs.SINGLES), verbs.fit.ROLES, verbs.fit.ACTS)


def create():
    base, _, header = previous.create()
    panels = {"original": base}
    header.update(variants=PINS, setup_ms={}, selected="joint")
    for name in PINS:
        start = perf_counter_ns()
        fitted = model.qualify_files(load(name))
        _, panel = vote.qualify_panels(fitted, verbs.fit.ARM, acts=verbs.fit.ACTS, reading=verbs.Frame)["words"]
        singles = {k: model.Panel([v], acts=verbs.fit.ACTS, reading=verbs.Frame) for k, v in fitted.items()}
        panels[name] = verbs.Factory(prior=base.prior, panel=panel, singles=singles, dictionary=base.dictionary)
        header["setup_ms"][name] = round((perf_counter_ns()-start)/1.e6, 4)
    return panels, header


def capture(source):
    from dialogue import Chat

    panels, header = create()
    prompts = source.schedule()
    lines = sorted({s for p in prompts for s in p})
    header["parity"] = {
        name: dict(whole=vote.compare(factory.panel, lines),
                   individual={k: model.scope_native.compare(p.models[0], lines)
                               for k, p in factory.singles.items()}) for name, factory in panels.items()}
    joint = panels["joint"]
    chats = dict(plain=Chat(), observer=Chat(candidate=joint.prior()))
    for name in ARMS[2:]:
        candidate = panels[name]() if name in panels else joint(name)
        chats[name] = Chat(candidate=candidate)
    return previous.collect(source.INPUTS, prompts, header, chats, joint, "joint")


def retention():
    panels, header = create()
    return previous.retention(setup=(panels["joint"], None, header))
