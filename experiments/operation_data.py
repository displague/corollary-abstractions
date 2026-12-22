"""First-step labels on the pinned train split. Nothing here is a chat recognizer."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
import re

from operation_program import INVALID, Python
from quantity_literals import NUM, parse
import word_problem_coverage as corpus


FIRST = re.compile(r"<<(\d{1,8})([+*/-])(\d{1,8})=(-?\d{1,16})>>")


def annotation(question, solution):
    first = solution.find("<<")
    match = FIRST.match(solution, first) if first >= 0 else None
    if not match:
        return None
    x, symbol, y, total = match.groups()
    op, a, b = "+-*/".index(symbol), int(x), int(y)
    result = Python.calculate(op, a, b)
    if a == b or result == INVALID or result != int(total):
        return None
    text = parse(question)
    if not text or text.values.count(a) != 1 or text.values.count(b) != 1:
        return None
    i, j = text.values.index(a), text.values.index(b)
    if op in (0, 2):
        i, j = sorted((i, j))
    return text, (op, i, j)


def source():
    import pyarrow.parquet as pq
    manifest = json.loads((corpus.SOURCES / "manifest.json").read_bytes())
    data = next(s for s in manifest["sources"] if s["id"] == corpus.GSM)
    pin, = (item for item in data["files"] if item["filename"].startswith("main/train-"))
    path = corpus.ROOT/manifest["archive_dir"]/data["archive_subdir"]/pin["filename"]
    corpus.verify(path, pin)
    with pq.ParquetFile(path) as table:
        if table.metadata.num_rows != pin["row_count"]:
            raise ValueError("GSM train count changed")
        for batch in table.iter_batches(columns=["question", "answer"], use_threads=False):
            for q, a in zip(batch.column("question"), batch.column("answer"), strict=True):
                yield q.as_py(), a.as_py()


def partition(pairs, excluded):
    groups = defaultdict(dict)
    stats = Counter()
    for q, a in pairs:
        stats["read"] += 1
        row = annotation(q, a)
        if row:
            stats["eligible"] += 1
            text, target = row
            groups[text.words].setdefault(target, text)
    train, test = [], []
    for words, labelled in sorted(groups.items()):
        if len(labelled) != 1:
            stats["conflicts"] += 1
            continue
        if words in excluded:
            stats["overlap"] += 1
            continue
        bucket = int.from_bytes(sha256(" ".join(words).encode()).digest(), "big") % 5
        (target, text), = labelled.items()
        (train if bucket else test).append((text, target))
    counts = dict(stats, groups=len(groups), conflicts=stats["conflicts"], overlap=stats["overlap"])
    for name, rows in (("train", train), ("held", test)):
        signature = json.dumps([(t.words, t.values, p) for t, p in rows], separators=(",", ":"))
        counts[name] = dict(total=len(rows), operations=[sum(p[0] == k for _, p in rows) for k in range(4)],
                            reverse=[sum(p[0] == k and p[1] > p[2] for _, p in rows) for k in (1, 3)],
                            sha256=sha256(signature.encode()).hexdigest())
    return train, test, counts


class Controls:
    """No word order. Nearest TF-IDF cosine neighbor among equal mention counts."""
    def __init__(self, train):
        modes = defaultdict(Counter)
        frequency = Counter()
        self.programs = []
        for text, choice in train:
            modes[len(text.values)][choice] += 1
            frequency.update(set(text.words) - {NUM})
            self.programs.append(choice)
        self.popular = {n: min(c, key=lambda p: (-c[p], p)) for n, c in modes.items()}
        self.idf = {w: math.log((1+len(train))/(1+n))+1 for w, n in frequency.items()}
        self.postings = defaultdict(list)
        for i, (t, _) in enumerate(train):
            for word, value in self.vector(t).items():
                self.postings[len(t.values), word].append((i, value))

    def vector(self, text):
        vector = {w: count*self.idf[w] for w, count in Counter(text.words).items() if w in self.idf}
        norm = math.sqrt(sum(x*x for x in vector.values()))
        return {w: x/norm for w, x in vector.items()}

    def mode(self, text):
        return self.popular.get(len(text.values), (2, 0, 1))

    def bag(self, text):
        scores = Counter()
        for word, weight in self.vector(text).items():
            for i, x in self.postings.get((len(text.values), word), ()):
                scores[i] += x*weight
        if not scores:
            return self.mode(text)
        return self.programs[min(scores, key=lambda i: (-scores[i], i))]
