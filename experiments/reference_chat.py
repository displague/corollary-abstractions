"""Read-only offline reference proposals. No inference-time language rules."""

import json
import pickle


def utterances(recent):
    return [(who, line) for pair in recent[-4:]
            for who, line in zip(("user", "assistant"), pair, strict=True)]


class References:
    def __init__(self, results, name="reference-context"):
        self.directory = results / name
        self.status = "on demand" if self.directory.is_dir() else "no checkpoints"
        self.models = None
        self.last = None

    def consider(self, recent, query):
        """Called only for an unmatched offline turn in comparison mode."""
        self.last = None
        if not recent or self.status in {"no checkpoints", "unavailable"}:
            return None
        history = utterances(recent)
        try:
            import reference_reader as rr
            if self.models is None:
                self.models = [rr.load(self.directory, seed) for seed in rr.SEEDS]
                if any(m.vocab != self.models[0].vocab for m in self.models):
                    raise ValueError("Inconsistent reference vocabularies")
                self.status = "loaded"
            reading = rr.propose(self.models, history, query)
        except (ImportError, OSError, RuntimeError, KeyError, TypeError, IndexError, ValueError,
                AttributeError, EOFError, pickle.UnpicklingError):
            self.status = "unavailable"
            self.models = None
            return None
        if reading is None:
            return None
        channel, passage = history[reading.index]
        # A previous proposal is left blank in the evidence. Never
        # recycle a model's interpretation as conversational testimony.
        if not passage or any(len(rr.words(s, rr.WIDTH+1)) > rr.WIDTH for s in (passage, query)):
            return None
        self.last = reading
        author = "You said" if channel == "user" else "I said"
        subject = {"user": "you", "assistant": "me", "third": "someone else"}[reading.subject]
        scope = "hypothetical" if reading.scope == "hypothetical" else "reported"
        return (f"Tiny · {author} {json.dumps(passage, ensure_ascii=False)}\n"
                f"My guess is that this was {scope} and concerned {subject}.")
