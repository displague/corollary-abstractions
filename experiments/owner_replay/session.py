"""Offline candidate for the existing Chat binding. Experimental, no default selection."""

from dataclasses import dataclass

from experiments.owner_choice import learn, native
from experiments.owner_choice.policy import resolve
from .joint import reader


@dataclass(frozen=True)
class Proposal:
    action: int | str
    text: str
    basis: str
    sources: tuple[str, ...]


def render(choice, lines):
    """Expose the attribute assumed in the result and the exact supporting turns."""
    sources = tuple(lines[r.source] for r in choice.readings)
    evidence = " ".join(f"“{s}”" for s in sources)
    if choice.kind == "refuse" or not sources:
        return None
    first = choice.readings[0]
    item, box = first.item, first.container
    if choice.kind == "ask":
        text = f"Whose {box} did you mean?"
        why = f"I read two different limits for {item}. {evidence}"
    elif choice.kind == "missing":
        text = f"I don't know the {box}'s capacity for {item}."
        why = f"I couldn't establish a limit from these statements. {evidence}"
    else:
        subject = f"{first.owner.capitalize()}'s {box}" if len(sources) == 1 else f"Either {box}"
        text = f"{subject} can hold {choice.value} {item}."
        why = f"I read this as a question about capacity. {evidence}"
    return Proposal(choice.action, text, why, sources)


class Panel:
    """Only the immutable fits are shared by sessions. No conversations are cached."""
    def __init__(self):
        self.models = tuple(native.load("words", seed) for seed in learn.SEEDS)
        self.readers = tuple(reader(m) for m in self.models)

    def intent(self, text):
        return tuple(learn.predict(model, text)[0] for model in self.models)

    def choose(self, lines, query):
        proposals = [read(lines, query).decision for read in self.readers]
        return proposals[0] if all(p == proposals[0] for p in proposals) else None


class Candidate:
    """Hold raw recent inputs only. Do not promote candidate readings into facts."""
    def __init__(self, panel, gated):
        self.panel = panel
        self.gated = gated
        self.reset()

    def reset(self):
        self.lines = ()
        self.pending = None
        self.last = None

    def reply(self, text):
        self.last = None
        if self.pending is not None:
            prior, self.pending = self.pending, None
            tokens = {t.lower() for t in learn.tokenize(text)}
            owners = [r.owner for r in prior.readings if r.owner in tokens]
            if (len(owners) == 1 and not any(t.isdecimal() for t in tokens)
                    and (not self.gated or set(self.panel.intent(text)) == {"reply"})):
                choice = resolve(prior, owners[0])
            else:
                # A correction or fresh observation must not select an old branch.
                self.lines = (*self.lines, text)[-7:]
                return None
        else:
            # New evidence and unrelated turns enter the same bounded history.
            # A displayed answer never goes back into it.
            choice = None
            if len(self.lines) >= 3 and not any(t.isdecimal() for t in learn.tokenize(text)):
                if not self.gated or set(self.panel.intent(text)) == {"ask"}:
                    choice = self.panel.choose(self.lines, text)
            if choice is None or choice.kind == "refuse":
                self.lines = (*self.lines, text)[-7:]
                return None
        self.last = render(choice, self.lines)
        if self.last is None:
            return None
        if choice.kind == "ask":
            self.pending = choice
        return self.last.text, self.last.basis
