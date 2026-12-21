"""Opt-in access to one local source of proportional assumptions."""

from external_rates import Ambiguous, LABELS, MARKS, PASS
from reader_registry import Registry


class RateReader:
    """rates v1. Request -> label. Chat applies the reader's vocabulary guard."""

    def __init__(self, results, *, support):
        import source_reader
        if support:
            import source_support
            self.models = [source_support.load(results / "source-support", seed)
                           for seed in source_reader.SEEDS]
        else:
            self.models = [source_reader.load(results / "source-rates", "ordered", seed)
                           for seed in source_reader.SEEDS]
        self.strict = not support
        self.vocab = self.models[0].vocab

    def classify(self, request):
        from source_reader import consensus
        return consensus(self.models, request)


def rate_registry(results):
    registry = Registry()
    registry.register("rates", 1, "ordered", lambda: RateReader(results, support=False))
    registry.register("rates", 1, "support", lambda: RateReader(results, support=True))
    return registry


class Session:
    def __init__(self, book, binding):
        self.book = book
        self.binding = binding
        self.active = self.last = None

    def reply(self, text, compare):
        try:
            request = self.book.request(text, self.active)
        except Ambiguous:
            return ("Several rates match. Which two units are you converting between?",
                    "I need one unambiguous row in your source.")
        if request is None:
            return None
        named = set(request.tokens).intersection(MARKS)
        reader = self.binding.load() if self.binding else None
        if reader is None:
            if len(named) != 2:
                return None
            return ("I couldn't load the source readers for this calculation.",
                    "I need the configured source reader and its checkpoints.")
        choice = self.binding.classify(request)
        selected = request.resolve(choice if isinstance(choice, str) and choice in LABELS else PASS,
                                   getattr(reader, "vocab", ()), strict=getattr(reader, "strict", True))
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
