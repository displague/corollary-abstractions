"""Offline weak labels for selecting two numeric mentions in a word problem.

Only the first calculator annotation supplies a label. The model input contains
question words and masks, never the operands, product or solution text.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path

if __package__:
    from . import word_problem_coverage as coverage
else:
    import word_problem_coverage as coverage


Example = tuple[tuple[str, ...], tuple[int, int]]
_PRODUCT = re.compile(r"<<([1-9][0-9]*)\*([1-9][0-9]*)=([1-9][0-9]*)>>")
# Reject compound numbers before tokenization can split them into digit runs.
_UNSUPPORTED = re.compile(
    r"\.\d|\d\s*[/⁄∕]\s*\d|[-−]\s*[$£€]?\s*\d|\d,\d{3}(?!\d)|[%¼½¾⅐-⅞]"
)
_TOKEN = re.compile(r"\d+|[^\W\d_]+")


def extract(question: str, answer: str) -> Example | None:
    """Label the unordered pair of zero-based number indices, not token indices."""
    if not question or not answer or _UNSUPPORTED.search(question):
        return None
    first = answer.find("<<")
    if first < 0 or not (match := _PRODUCT.match(answer, first)):
        return None
    left, right, product = map(int, match.groups())
    if left == right or left * right != product:
        return None

    words, numbers = [], []
    for token in _TOKEN.findall(question.lower()):
        if token.isdecimal():
            numbers.append(int(token))
            words.append("<num>")
        elif token.isalpha():
            words.append(token)
        else:
            return None
    if len(numbers) < 3 or len(words) > 128:
        return None
    if numbers.count(left) != 1 or numbers.count(right) != 1:
        return None
    i, j = sorted((numbers.index(left), numbers.index(right)))
    return tuple(words), (i, j)


def rows(path: str | Path | None = None) -> Iterator[Example]:
    """Stream only the pinned GSM8K main train parquet, even with a path override."""
    manifest = json.loads((coverage.SOURCES / "manifest.json").read_bytes())
    source = next(s for s in manifest["sources"] if s["id"] == coverage.GSM)
    (pin,) = (f for f in source["files"] if f["filename"].startswith("main/train-"))
    if path is None:
        path = (
            coverage.ROOT
            / manifest["archive_dir"]
            / source["archive_subdir"]
            / pin["filename"]
        )
    path = Path(path)
    coverage.verify(path, pin)

    import pyarrow.parquet as pq

    with pq.ParquetFile(path) as parquet:
        if parquet.metadata.num_rows != pin["row_count"]:
            raise ValueError(f"Row count mismatch for {path.name}")
        for batch in parquet.iter_batches(
            columns=["question", "answer"], use_threads=False
        ):
            for question, answer in zip(
                batch.column("question"), batch.column("answer"), strict=True
            ):
                item = extract(question.as_py(), answer.as_py())
                if item is not None:
                    yield item
