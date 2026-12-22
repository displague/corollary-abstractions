"""Read the repeated entities as one finite relation. No scene files or label inputs."""

from collections import Counter
from itertools import combinations, product
import math

import torch

from experiments.owner_choice import learn
from experiments.owner_choice.language import Prediction
from experiments.owner_choice.policy import Entry, Query, decide, resolve


def partitions(terms, size):
    """Yield assignments of a single recurring token per row. Ignore token order."""
    supports = {}
    for i, row in enumerate(terms):
        for term in row:
            supports[term] = supports.get(term, 0) | (1 << i)
    full = (1 << len(terms)) - 1
    available = sorted(k for k, v in supports.items() if v != full)
    for names in combinations(available, size):
        if sum(supports[n].bit_count() for n in names) != len(terms):
            continue
        covered = 0
        for n in names:
            covered |= supports[n]
        if covered == full:
            yield tuple(next(n for n in names if n in row) for row in terms)


def grids(terms, query):
    """Two items in the same container. Include missing, conflicting and extra-owner probes."""
    common = sorted(query.intersection(*terms))
    owners = list(partitions(terms, 2))
    if len(terms) == 5:
        owners.extend(partitions(terms, 3))
    for people, items in product(owners, partitions(terms, 2)):
        if not set(people).isdisjoint(items):
            continue
        if len(set(zip(people, items))) != min(len(terms), 2*len(set(people))):
            continue
        selected = query.intersection(items)
        named = query.intersection(people)
        if len(selected) != 1 or len(named) > 1:
            continue
        for container in common:
            yield people, items, Query(container, next(iter(selected)), next(iter(named), None))


def rarity():
    """No pointers. Prefer words less frequent in the original training input."""
    counts = Counter(t.lower() for tokens, _ in learn.examples() for t in tokens if t.isalpha())
    return {term: -math.log1p(n) for term, n in counts.items()}


def lexical(weights, tokens):
    scores = {t.lower(): weights.get(t.lower(), 0.) for t in tokens if t.isalpha()}
    return [scores] * 3, None


@torch.inference_mode()
def neural(model, tokens):
    """No independent sentence argmax, including on hard-to-recognize evidence."""
    ids, features = learn.encode(tokens, model.vocab, model.arm)
    intents, pointers = model(torch.tensor([ids]), torch.tensor([features]))
    scores = []
    for column in pointers[0, 1:len(tokens)+1, :3].T.tolist():
        by_word = {}
        for token, value in zip(tokens, column, strict=True):
            if token.isalpha():
                word = token.lower()
                by_word[word] = max(by_word.get(word, -math.inf), value)
        scores.append(by_word)
    return scores, bool(intents[0, 0] > intents[0, 1])


def bind(rows, question):
    """Maximize the total slot scores subject to the shared identity constraints."""
    terms = [set(row[0]) for row in rows]
    if len(set.union(*terms)) > 32:
        return None
    options = grids(terms, set(question[0]))

    def score(candidate):
        owners, items, q = candidate
        values = [question[1][q.container], question[2][q.item]]
        if q.owner:
            values.append(question[0][q.owner])
        for row, owner, item in zip(rows, owners, items, strict=True):
            values.extend((row[0][owner], row[1][q.container], row[2][item]))
        return math.fsum(values)

    return max(options, key=score, default=None)


def reader(model=None, classify=None):
    """Only this task's inquiry format is supported. Nothing here detects intent for chat."""
    if model is None:
        if classify is None:
            raise ValueError("An attribute classifier is required")
        weights = rarity()

    def features(tokens):
        return lexical(weights, tokens) if model is None else neural(model, tokens)

    def infer(lines, current, pending=None):
        tokens = [learn.tokenize(s) for s in lines]
        query = learn.tokenize(current if pending is None else pending[0])
        reply = learn.tokenize(current) if pending is not None else []
        declined = Prediction(None, None)
        visible = [*tokens, query]
        if pending is not None:
            visible.append(reply)
        if (any(not t or len(t) >= learn.WIDTH for t in visible)
                or any(t.isdecimal() and len(t) > 12 for line in visible for t in line)):
            return declined
        facts = []
        for i, ts in enumerate(tokens):
            numbers = [t for t in ts if t.isdecimal()]
            if len(numbers) > 1:
                return declined
            if numbers:
                facts.append((i, int(numbers[0]), *features(ts)))
        if not 3 <= len(facts) <= 5:
            return declined
        candidate = bind([f[2] for f in facts], features(query)[0])
        if candidate is None:
            return declined
        owners, items, q = candidate
        labels = ([f[3] for f in facts] if classify is None
                  else classify([lines[f[0]] for f in facts]))
        entries = tuple(Entry(who, q.container, item, n if positive else None, source)
                        for who, item, (source, n, _, _), positive in
                        zip(owners, items, facts, labels, strict=True))
        choice = decide(entries, q)
        selected = None
        if pending:
            if choice.kind != "ask":
                return declined
            named = set(owners).intersection(t.lower() for t in reply)
            selected = next(iter(named)) if len(named) == 1 else None
            choice = resolve(choice, selected)
        raw = (owners, items, (q.container, q.item, q.owner), labels, selected)
        return Prediction(choice.action, raw, choice)

    return infer
