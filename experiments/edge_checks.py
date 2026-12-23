"""Independent frozen EWT edge reader and held-out audit (standard library)."""
from collections import Counter, defaultdict
from functools import lru_cache
import math
from pathlib import Path
import re

PIN = 0x6A3BA6513DF416BF
SIZE = 15_040_965
SEEDS = (11, 23, 47)
LABELS = ("cheap", "seed11", "seed23", "seed47")
NOUNS = {"NOUN", "PROPN"}


def fnv(data):
    result = 0xCBF29CE484222325
    for byte in data:
        result = ((result ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return result


def accept_word(word):
    return word.isalpha()


def unpack(weights_line):
    if isinstance(weights_line, bytes):
        weights_line = weights_line.decode("ascii")
    if len(weights_line.splitlines()) != 1:
        raise ValueError("weights must contain exactly one line")
    tokens = weights_line.split()
    if len(tokens) != 824 or tokens[:2] != ["edge177-v1", f"{PIN:016x}"]:
        raise ValueError("wrong weight shape or pin")
    models = []
    for index, seed in enumerate(SEEDS):
        start = 2 + index * 274
        if tokens[start] != str(seed):
            raise ValueError("unexpected seed")
        flat = tuple(map(float, tokens[start + 1:start + 274]))
        if not all(math.isfinite(w) and abs(w) <= 1000 for w in flat):
            raise ValueError("invalid parameter")
        models.append(flat)
    return models


def corpus_index(corpus_bytes):
    if len(corpus_bytes) != SIZE or fnv(corpus_bytes) != PIN:
        raise ValueError("corpus pin mismatch")
    lexical = defaultdict(Counter)
    partitions = [[], []]
    documents = [set(), set()]
    current = None
    # Each sentence is represented separately. The newdoc metadata sets the split,
    # but every token and dependency remains attached only to its own sentence.
    for sentence in re.split(r"\n\s*\n", corpus_bytes.decode("utf-8")):
        tokens = {}
        for line in sentence.splitlines():
            if line.startswith("# newdoc id = "):
                current = line.removeprefix("# newdoc id = ")
            elif line and not line.startswith("#"):
                fields = line.split("\t")
                if len(fields) != 10:
                    raise ValueError("invalid CoNLL-U row")
                if fields[0].isascii() and fields[0].isdecimal():
                    tokens[int(fields[0])] = (
                        fields[1], fields[3], int(fields[6]), fields[7].partition(":")[0]
                    )
        if not tokens:
            continue
        if current is None:
            raise ValueError("missing document id")
        test = fnv(current.encode("utf-8")) % 5 == 0
        documents[test].add(current)
        if not test:
            for word, pos, _, _ in tokens.values():
                lexical[word.lower()].update((
                    "total", pos,
                ))
        for index, (left, left_pos, head, relation) in tokens.items():
            if index + 1 not in tokens:
                continue
            right, right_pos, _, _ = tokens[index + 1]
            if not accept_word(left) or not accept_word(right):
                continue
            positive = head == index + 1 and relation in {"amod", "compound"} and right_pos in NOUNS
            hard = not positive and right_pos in NOUNS and left_pos in (NOUNS | {"ADJ"})
            partitions[test].append((left, right, positive, hard))
            if not test:
                lexical[left.lower()]["left"] += 1
                lexical[right.lower()]["right"] += 1
                lexical[left.lower()]["left_positive"] += positive
                lexical[right.lower()]["right_positive"] += positive
    assert documents[0].isdisjoint(documents[1])
    assert all(fnv(doc.encode()) % 5 == 0 for doc in documents[1])
    return lexical, partitions, documents


def sigmoid(x):
    # Avoid overflow for the full valid serialized weight range.
    if x < 0:
        e = math.exp(x)
        return e / (1 + e)
    return 1 / (1 + math.exp(-x))


def logit(p):
    return math.log(p / (1 - p))


def make_reader(lex, prior, models):
    @lru_cache(maxsize=32_768)
    def side(word):
        count = lex.get(word.lower(), Counter())

        def smoothed(hits, total, p):
            return (hits + 8 * p) / (total + 8)

        lower = word.lower()
        return (
            smoothed(count["NOUN"] + count["PROPN"], count["total"], .25),
            smoothed(count["ADJ"], count["total"], .08),
            smoothed(count["VERB"] + count["AUX"], count["total"], .18),
            smoothed(count["PROPN"], count["total"], .06),
            smoothed(count["left_positive"], count["left"], prior),
            smoothed(count["right_positive"], count["right"], prior),
            min(math.log(1 + count["total"]), 10) / 10,
            min(len(word) / 12, 1),
            bool(word and word[0].isupper()),
            all(char.isupper() for char in word),
            *(lower.endswith(suffix) for suffix in ("s", "ing", "ed", "ly", "al", "ion")),
        )

    def score(left, right):
        if not accept_word(left) or not accept_word(right):
            return [0.0] * 4
        features = side(left) + side(right)
        output = [sigmoid(logit(features[4]) + logit(features[21]) - logit(prior))]
        for weights in models:
            units = []
            for offset in range(0, 272, 34):
                affine = math.fsum(x * y for x, y in zip(features, weights[offset:offset + 32]))
                units.append(math.tanh(affine + weights[offset + 32]) * weights[offset + 33])
            output.append(sigmoid(math.fsum(units) + weights[-1]))
        return output

    return score


def load(corpus_bytes, weights_line):
    """Return a callable yielding the cheap control then the 11, 23, 47 scores."""
    models = unpack(weights_line)
    lex, (train, _), _ = corpus_index(corpus_bytes)
    prior = sum(row[2] for row in train) / len(train)
    return make_reader(lex, prior, models)


def summarize(predictions, threshold=.5):
    counts = Counter()
    bins = defaultdict(lambda: [0, 0.0, 0])
    squares = []
    for score, positive, hard in predictions:
        counts["tp" if positive and score >= threshold else
               "fn" if positive else "fp" if score >= threshold else "tn"] += 1
        counts["hard"] += hard
        counts["hard_fp"] += hard and score >= threshold
        squares.append((score - positive) ** 2)
        bucket = bins[min(int(score * 10), 9)]
        bucket[0] += 1
        bucket[1] += score
        bucket[2] += positive
    n = len(predictions)
    return ([counts[key] for key in ("tp", "fp", "tn", "fn")],
            counts["hard_fp"], counts["hard"],
            math.fsum(squares) / n,
            math.fsum(abs(bucket[1] - bucket[2]) for bucket in bins.values()) / n)


def audit(corpus_bytes, weights_line):
    models = unpack(weights_line)
    lex, (train, test), documents = corpus_index(corpus_bytes)
    positive_train = sum(row[2] for row in train)
    positive_test = sum(row[2] for row in test)
    print("document split:", [len(docs) for docs in documents])
    print("train, heldout, lexical:", len(train), positive_train, len(test), positive_test, len(lex))
    assert (len(train), positive_train, len(test), positive_test, len(lex)) == (
        116320, 10111, 29461, 2434, 14510,
    )
    reader = make_reader(lex, positive_train / len(train), models)
    all_predictions = [[] for _ in LABELS]
    unseen_predictions = [[] for _ in LABELS]
    for left, right, positive, hard in test:
        unseen = left.lower() not in lex or right.lower() not in lex
        for index, p in enumerate(reader(left, right)):
            triple = (p, positive, hard)
            all_predictions[index].append(triple)
            if unseen:
                unseen_predictions[index].append(triple)
    expected = (
        ([1055, 154, 26873, 1379], 103, 816, .035021, .032257),
        ([1254, 149, 26878, 1180], 111, 816, .037960, .036222),
        ([1293, 167, 26860, 1141], 110, 816, .035674, .032991),
        ([1341, 181, 26846, 1093], 122, 816, .035501, .031346),
    )
    unseen_expected = (
        ([89, 26, 3340, 633], 17, 414, .112678, .108209),
        ([38, 10, 3356, 684], 9, 414, .146456, .152513),
        ([24, 4, 3362, 698], 2, 414, .141950, .149321),
        ([56, 10, 3356, 666], 8, 414, .140944, .147109),
    )
    for predictions, reference, label in (
        (all_predictions, expected, "heldout"),
        (unseen_predictions, unseen_expected, "unseen"),
    ):
        for name, rows, target in zip(LABELS, predictions, reference):
            actual = summarize(rows)
            print(label, name, actual)
            assert actual[:3] == target[:3]
            assert all(abs(a - b) <= .00000051 for a, b in zip(actual[3:], target[3:]))
    assert reader("!", "word") == [0.0] * 4
    assert reader("", "word") == [0.0] * 4
    fields = weights_line.split()
    for mutate in (
        lambda t: t[:-1],
        lambda t: t + ["0"],
        lambda t: t[:1] + ["0"] + t[2:],
        lambda t: t[:2] + ["12"] + t[3:],
        lambda t: t[:3] + ["NaN"] + t[4:],
        lambda t: t[:3] + ["inf"] + t[4:],
        lambda t: t[:3] + ["1001"] + t[4:],
    ):
        try:
            unpack(" ".join(mutate(fields)))
        except ValueError:
            pass
        else:
            raise AssertionError("weight mutation accepted")
    for corpus in (corpus_bytes[:-1], b"x" + corpus_bytes[1:]):
        try:
            corpus_index(corpus)
        except ValueError:
            pass
        else:
            raise AssertionError("corpus mutation accepted")
    # A well-formed changed output bias must affect only its own seed. The
    # controls and sibling models cannot depend on another seed's parameters.
    changed = list(fields)
    changed[275] = str(float(changed[275]) + 0.5)
    modified = make_reader(lex, positive_train / len(train), unpack(" ".join(changed)))
    base_scores = reader("good", "reason")
    mutated_scores = modified("good", "reason")
    assert base_scores[0] == mutated_scores[0]
    assert mutated_scores[1] > base_scores[1]
    assert base_scores[2:] == mutated_scores[2:]
    print("mutation controls passed")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    corpus = root.parent / "data_sources" / "archives" / "ewt" / "en_ewt-ud-train.conllu"
    weights = root / "unit_edge_weights.txt"
    if not __debug__:
        raise RuntimeError("use Python without optimization")
    audit(corpus.read_bytes(), weights.read_text(encoding="ascii"))
