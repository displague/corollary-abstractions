"""Project proposed corrections in memory. See REPAIRS-REPEAT.md."""
import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re
import sys
from unittest.mock import patch

import torch

from experiments import role_session
from experiments.owner_choice import plain
from . import opening, repair_trial as trial, repair_fit as fit, reserve, support
from .support_repeat import Together

PIN = "f254053a19b78a2653f7078bed97675c801639476b69c8198fa311d61222113e"
INPUTS = "2c07a11a302d9e89b449b469e0355c5d700cc3312b98a51b9c1bb772d2acaab2"
KEYS = "1cde54e286fae82d9237b6496f0fc4292c27cec76dc27bbf581e52c678774245"


def augmented(directory=fit.ROOT/"repair-augmented"):
    ledger = (fit.ROOT/"repair_augmented.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(ledger).hexdigest() != PIN:
        raise ValueError("Changed augmented ledger")
    path = directory/"augmented.pt"
    if (set(directory.iterdir()) != {path} or path.is_symlink()
            or not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("Unexpected augmented fit")
    return fit.load("augmented", path.read_bytes(), json.loads(ledger)["weights"]["augmented"], None)


@dataclass(frozen=True)
class Projection(support.Statement):
    amendments: tuple[str, ...]


class Revision(reserve.Reserve):
    """Keep edits private to one seven-entry candidate history.

    Preserve the original line for endorsement, the correction for the
    explanation and the original identity for matching. No write to Chat's
    other stores. A predicted edit may be wrong even if the numbers bind.
    """
    def __init__(self, reader, predict, endorsed, *, require_both=False):
        self.predict = predict
        self.require_both = require_both
        super().__init__(reader, identify=Together(), endorsed=endorsed)

    def reset(self):
        super().reset()
        self.changes = 0

    def observed(self, row):
        if row is None or row.count is None:
            return None
        eligible = [(i, old) for i, old in enumerate(self.lines[:-1])
                    if old and old.count is not None and self.endorsed(old.text) is True][-2:]
        if not eligible or not self.predict(row.text):
            return None
        if self.require_both and self.endorsed(row.text) is not True:
            return None
        index = 0 if len(eligible) == 1 else trial.pointer([s.text for _, s in eligible], row.text)
        position, original = eligible[index]
        if original.count == row.count:
            return None
        trail = original.amendments if isinstance(original, Projection) else ()
        if len(trail) >= 6:
            return None  # Never discard part of a correction chain to make it fit.
        edited = Projection(original.text, original.terms, original.kind, row.count,
                            (*trail, row.text))
        # Move the projection to the current position. Its source is still
        # the original assertion. The link supplies both lines on request.
        previous = list(self.lines[:-1])
        previous[position] = None
        self.lines = (*previous, edited)
        self.changes += 1
        return (f"I took that as a change from {original.count} to {row.count}.",
                f"I read “{row.text}” as a correction to “{original.text}”"
                + "".join(f" after “{s}”" for s in trail))

    @staticmethod
    def render(query, verdict):
        result = support.render(query, verdict)
        changes = tuple(raw for line in verdict.rows if isinstance(line, Projection)
                        for raw in line.amendments)
        if not changes:
            return result
        explanation = " ".join(f"I used the proposed correction “{s}”." for s in changes)
        return replace(result, basis=result.basis+" "+explanation, sources=result.sources+changes)


def state(rows, keys):
    classifier = augmented()
    old = list(fit.samples())
    training = old + [(line, False) for group in fit.c.OPENED for pair in fit.c.pairs(group) for line in pair]
    mask = {tuple(fit.mask(s)[0]) for s, _ in training}
    overlap = sum(tuple(fit.mask(r[k])[0]) in mask for r in rows for k in ("a", "b"))
    methods = {}
    for name, classify in (("augmented", classifier),
                           ("punctuation", lambda s: len(re.findall(r"[.,?!]", s)) > 1)):
        for links in (True, False):
            def decide(facts, raw):
                if not classify(raw):
                    return None
                return trial.pointer(facts, raw) if links else 1
            methods[name+("-links" if links else "-last")] = trial.measure(rows, keys=keys, decide=decide)
    return dict(methods=methods, overlap=overlap, training=len(training),
                single_edits=sum(flag and len(fit.mask(t)[1]) == 1 for t, flag in old),
                single_others=sum(not flag and len(fit.mask(t)[1]) == 1 for t, flag in old))


def audit(rows, keys, traces):
    """Compare actual projected edits with labels after the last answer."""
    clean, target, other, spurious, grounded = 0, 0, 0, 0, 0
    labels = trial.read("keys", keys)
    for i, (story, label) in enumerate(zip(rows, labels, strict=True)):
        first, second, third, fourth = traces[4*i:4*i+4]
        for name, a, b in (("a", first, second), ("b", third, fourth)):
            if a[:2] != b[:2]:
                raise ValueError("Question affected the prior transition")
            setup, source = a[:2]
            clean += not setup
            slot = label[name]
            if source is None:
                continue
            if slot is None:
                spurious += 1
            elif source != story["facts"][slot]:
                other += 1
            else:
                target += 1
                answer = (a, b)[slot][2]
                grounded += bool(not setup and answer and answer.action == trial.amount(story[name])
                                 and answer.attribute == label["kind"]
                                 and answer.sources == (source, story[name]))
    return dict(setup_edits=64-clean, target=target, other=other, control=spurious, cited=grounded)


def composed(public):
    from dialogue import Chat
    import whole_chat
    evidence = trial.prior
    name = "both-words-ordinary"
    word = evidence.fit.Predictor((evidence.RESULTS/"commitments"/(name+".pt")).read_bytes(), name,
                                  evidence.verify()["weights"][name], None)
    ledger, files = trial.verify()
    original = fit.load("words", files["words"], ledger["weights"]["words"], None)
    property_reader = support.Reader(reserve.scope_sparse.Sparse())
    methods = {}
    extra = augmented()
    for kind, predict in (("original", original), ("augmented", extra), ("guarded", extra)):
        def candidate():
            return Revision(property_reader, predict, word, require_both=kind == "guarded")

        def factory():
            return Chat(candidate=candidate())

        if public:
            methods[kind] = role_session._run(candidate(), Chat, whole_chat)
            continue
        results = {}
        for cohort, pin, keys in (("first", trial.INPUTS, trial.KEYS), ("second", INPUTS, KEYS)):
            rows = trial.read("blind", pin)
            changes = []
            traces = []

            def ask(lines, q):
                session = factory()
                for line in lines[:-1]:
                    opening.in_chat.message(session, line)
                reader = session.candidate
                setup = reader.changes
                opening.in_chat.message(session, lines[-1])
                changes.append(reader.changes)
                source = reader.lines[-1].text if reader.changes > setup else None
                _, proposal = opening.in_chat.message(session, q)
                traces.append((setup, source, proposal))
                output = (proposal.action, proposal.attribute) if proposal else (None, None)
                opening.in_chat.reset(session)
                return output
            results[cohort] = trial.measure(rows, ask=ask, keys=keys)
            if len(changes) != 128 or changes[::2] != changes[1::2]:
                raise ValueError("Unexpected replay")
            results[cohort].update(changes=sum(changes[::2]), prefixes=sum(n > 0 for n in changes[::2]))
            results[cohort]["audit"] = audit(rows, keys, traces)
        for group in ("detour", "assent"):
            results[group] = reserve.snapshot(Chat, candidate, group)
        results["probes"] = opening.interruptions(factory)
        methods[kind] = results
    return methods


def run(mode):
    if mode == "verify":
        augmented()
        trial.verify()
        return dict(verified=3)
    if mode == "public":
        with patch.object(sys, "path", [str(fit.ROOT.parent), *sys.path]):
            return dict(methods=composed(True))
    rows = trial.read("blind", INPUTS)
    if mode == "reference":
        return trial.reference(rows, KEYS)
    if mode == "transferred":
        return trial.transferred(rows, KEYS)
    if mode == "state":
        return dict(first=state(trial.read("blind", trial.INPUTS), trial.KEYS),
                    second=state(rows, KEYS))
    with patch.object(sys, "path", [str(fit.ROOT.parent), *sys.path]):
        if mode == "frozen":
            return trial.frozen(rows, KEYS)
        return dict(methods=composed(False))


def provenance(mode):
    info = dict(torch=str(torch.__version__), python=sys.version.split()[0], threads=torch.get_num_threads())
    if mode not in ("public", "verify"):
        info.update(inputs=INPUTS, labels=KEYS)
    if mode in ("state", "chat"):
        info.update(first_inputs=trial.INPUTS, first_keys=trial.KEYS)
    if mode in ("state", "chat", "public", "verify"):
        info["augmented_ledger"] = PIN
    if mode in ("chat", "public", "verify", "transferred"):
        info["ledger"] = trial.LEDGER
    if mode in ("chat", "public", "frozen"):
        info["commitment_ledger"] = trial.prior.PIN
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reference", "transferred", "state", "frozen", "chat", "public", "verify"))
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        mode = parser.parse_args().mode
        result = run(mode)
    result.update(provenance(mode))
    print(json.dumps(result, sort_keys=True, indent=2))
