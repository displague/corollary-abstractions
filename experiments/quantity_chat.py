"""What is left of the Python word-problem session (ADR 0234).

The shared Rust session answers word problems now. `dialogue.py` is pinned by
saved studies, so it keeps its slot for a reader and this fills it with one
that never answers. To run the retired networks, check out v0.30.0.
"""


def _quantity(n, unit):
    # Only the display form changes. Keep the literal unit in memory.
    if 0 < n <= 1 and unit.endswith("s") and not unit.endswith(("ss", "us", "is")):
        unit = unit[:-1]
    return f"{n} {unit}".strip()


class Session:
    def __init__(self, results):
        self.status = "retired"
        self.models = self.native = self.problem = self.share = None
        self.links = []
        self.source = self.output = ""

    def interrupt(self):
        pass

    def _models(self):
        return None

    def reply(self, raw, **context):
        return None
