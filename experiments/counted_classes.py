"""Evidence for a proposed category count. Membership is empirical, not a fact write."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Count:
    category: str
    parts: tuple

    @property
    def total(self):
        return sum(n for n, word, path in self.parts if path)

    def explain(self, index):
        pieces = []
        for n, item, path in self.parts:
            chain = " → ".join(f"{index.lemma(k)} ({k})" for k in path) or "no supporting path"
            pieces.append(f"{n} {item} — {chain}")
        return (f"I used possible noun senses in Open English WordNet 2025 for {self.category}. "
                "I excluded items without a path. This can miss an item or use the wrong sense.\n"
                + "\n".join(pieces))


def count(proposal, index):
    if proposal is None:
        return None
    category, items = proposal
    if not index.known(category) or not all(index.known(item) for _, item in items):
        return None
    parts = tuple((n, item, index.path(item, category)) for n, item in items)
    return Count(category, parts) if any(path for _, _, path in parts) else None


def agree(votes):
    first, *rest = votes
    return first if all(other == first for other in rest) else None
