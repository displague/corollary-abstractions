"""Opt-in access to one local source of proportional assumptions."""

import pickle

from external_rates import Ambiguous, MARKS


class Session:
    def __init__(self, book, results):
        self.book = book
        self.directory = results / "source-rates"
        self.models = None
        self.unavailable = False
        self.active = self.last = None

    def _choose(self, request):
        if self.unavailable:
            return None
        try:
            import source_reader
            if self.models is None:
                self.models = [source_reader.load(self.directory, "ordered", seed)
                               for seed in source_reader.SEEDS]
            return source_reader.consensus(self.models, request)
        except (ImportError, OSError, RuntimeError, KeyError, TypeError, IndexError, ValueError,
                AttributeError, EOFError, pickle.UnpicklingError):
            self.unavailable = True
            return None

    def reply(self, text, compare):
        try:
            request = self.book.request(text, self.active)
        except Ambiguous:
            return ("Several rates match. Which two units are you converting between?",
                    "I need one unambiguous row in your source.")
        if request is None:
            return None
        named = set(request.tokens).intersection(MARKS)
        choice = self._choose(request)
        if choice is None:
            if len(named) != 2:
                return None
            return ("I couldn't load the source readers for this calculation.",
                    "I need PyTorch and the three ordered source checkpoints.")
        selected = request.resolve(choice, self.models[0].vocab)
        if selected is None:
            if len(named) != 2:
                return None
            return ("I found a rate, but I'm unsure which quantity you want.",
                    "The source readers did not establish a direction for this turn.")
        self.last = selected
        response, basis = self.book.answer(selected)
        if compare:
            row = self.book.rates[selected.row]
            known, target = ((row.item, row.resource) if selected.known == "item"
                             else (row.resource, row.item))
            response += f"\nTiny · {known} → {target}. I used the rate in your source."
        return response, basis
