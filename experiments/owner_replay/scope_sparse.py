"""Shared sparse heads for SCOPE.md. Only fitting needs Torch.

Both sentences and questions supervise the same signed property. A separate
three-way prediction controls which speech act, if any, the property modifies.
The first fit is deterministic. No labelled history or numeric value enters it.
"""

from collections import Counter
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import re


SOURCE = "b939e522f121311401cf775fb5363d824443e7573b3caa3b43a5093ed02b79c2"
CLASSES = ("limit", "now", "ask_limit", "ask_now", "other")
PENALTY = 0.1


def _terms(text):
    words = re.findall(r"[^\W\d_]+|\d+|[^\w\s]", text.casefold().replace("’", "'"))
    return dict.fromkeys("<num>" if t.isdecimal() else t for t in words)


def _weight(token):
    return 1 if token.isalpha() else 2


def _training():
    import torch

    raw = Path(__file__).with_name("scope_train.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != SOURCE:
        raise ValueError("Changed property training set")
    data = json.loads(raw)
    rows = [_terms(re.sub(r"\{\w+\}", "", s.replace("{n}", "0")))
            for k in CLASSES for s in data[k]]
    freq = Counter(t for row in rows for t in row)
    vocab = sorted(freq)
    x = torch.tensor([[_weight(t) if t in row else 0 for t in vocab] for row in rows],
                     dtype=torch.float64)
    x /= x.norm(dim=1, keepdim=True)
    labels = torch.arange(5).repeat_interleave(40)
    direct = torch.eye(5, dtype=x.dtype)[labels]
    # Columns 0..2 are statements, questions and other. Column 3 contrasts
    # the two attributes in either context, with zero target for other.
    shared = direct @ x.new_tensor([[1, 0, 0, 1], [1, 0, 0, -1],
                                    [0, 1, 0, 1], [0, 1, 0, -1], [0, 0, 1, 0]])
    gram = x @ x.T
    gram.diagonal().add_(PENALTY)
    return vocab, freq, x, gram, shared, direct


def diagnostics():
    """Exact leave-one-row-out ridge predictions using the diagonal of the inverse.

    Training-only development check. The vocabulary is fixed, and a held-only
    column has zero fitted weight. No evaluation data is required.
    """
    import torch

    _, _, _, gram, shared, direct = _training()
    y = torch.cat([shared, direct], dim=1)
    inv = torch.linalg.inv(gram)
    loo = y - (inv @ y) / inv.diag()[:, None]
    act = loo[:, :3].argmax(dim=1)
    label = torch.where(act == 2, 4, 2*act + (loo[:, 3] < 0))
    target = direct.argmax(dim=1)
    return dict(shared=int((label == target).sum()),
                direct=int((loo[:, 4:].argmax(dim=1) == target).sum()), total=len(target))


class Sparse:
    def __init__(self):
        import torch

        vocab, freq, x, gram, y, _ = _training()
        fit = x.T @ torch.linalg.solve(gram, y)
        # Absorb binary feature weights into the coefficients. The remaining
        # per-turn length normalization scales every logit equally at inference.
        self.weights = {t: tuple(round(_weight(t)*w, 10) for w in row)
                        for t, row in zip(vocab, fit.tolist(), strict=True)}
        self.freq = dict(freq)
        state = dict(classes=CLASSES, weights=self.weights, frequency=self.freq)
        encoded = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
        self.metadata = dict(source="scope_train.json", source_sha256=SOURCE, training=len(x),
                             penalty=PENALTY, features=len(vocab), coefficients=fit.numel(),
                             bytes=len(encoded), sha256=sha256(encoded).hexdigest())

    def classify(self, text):
        known = [self.weights[t] for t in _terms(text) if t in self.weights]
        if not known:
            return "other"
        fact, ask, other, property_score = map(fsum, zip(*known))
        if other >= max(fact, ask) or fact == ask or not property_score:
            return "other"
        return CLASSES[2*(ask > fact) + (property_score < 0)]

    def select(self, lines, question):
        """Return one index among statements already filtered by property.

        Use rare words shared verbatim, regardless of case, mention position
        or amount. Discount terms shared across many candidates. Require two
        anchors since a name or a single item alone cannot bind the request.
        """
        def anchors(text):
            return {w for w in _terms(text) if w.isalpha() and self.freq.get(w, 0) <= 1}

        query = anchors(question)
        shared = [anchors(line) & query for line in lines]
        counts = Counter(w for row in shared for w in row)
        weights = {w: 1 / ((1 + self.freq.get(w, 0))*n) for w, n in counts.items()}
        scores = [fsum(weights[w] for w in row) if len(row) >= 2 else 0 for row in shared]
        best = max(scores, default=0)
        return scores.index(best) if best and scores.count(best) == 1 else None
