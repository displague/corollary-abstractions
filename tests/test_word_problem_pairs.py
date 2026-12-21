"""Synthetic examples only. No dataset required."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments import word_problem_pairs as pairs


class ExtractTest(unittest.TestCase):
    def test_only_question_words_and_masks(self):
        question = "I had 21. Then I bought 6 packs of 4 for $9!"
        expected = (
            (
                "i",
                "had",
                "<num>",
                "then",
                "i",
                "bought",
                "<num>",
                "packs",
                "of",
                "<num>",
                "for",
                "<num>",
            ),
            (1, 2),
        )
        for expression in ("6*4=24", "4*6=24"):
            answer = f"Private words 700 <<{expression}>> then <<24+21=45>>"
            self.assertEqual(pairs.extract(question, answer), expected)

    def test_first_annotation_must_be_exact(self):
        for bad in (
            "",
            "2*3=6",
            "<<2+3=5>>",
            "<<2*3=7>>",
            "<<2 * 3=6>>",
            "<<0*3=0>>",
            "<<2*2=4>>",
            "<<-2*3=-6>>",
            "<<2.0*3=6>>",
            "<<2*3=6.0>>",
            "<<2*3=6>",
            "<<2*3=6+0>>",
        ):
            with self.subTest(bad=bad):
                self.assertIsNone(pairs.extract("0 2 3", bad))
                if "<<" in bad:
                    self.assertIsNone(pairs.extract("0 2 3", bad + " <<2*3=6>>"))

    def test_unique_operand_mentions(self):
        for question in ("2 3", "two 3 7 8", "2 7 8", "2 3 3", "02 2 3"):
            self.assertIsNone(pairs.extract(question, "<<2*3=6>>"))
        self.assertEqual(
            pairs.extract("Two 3 8 8 2", "<<2*3=6>>"),
            (("two",) + ("<num>",) * 4, (0, 3)),
        )

    def test_reject_unsupported_number_formats_even_on_distractors(self):
        for extra in (
            "0.3",
            ".5",
            "1/4",
            "1 / 4",
            "½",
            "-8",
            "−8",
            "-$8",
            "1,000",
            "8%",
        ):
            with self.subTest(extra=extra):
                self.assertIsNone(pairs.extract(f"2 3 9 {extra}", "<<2*3=6>>"))

    def test_token_limit_includes_the_masks(self):
        question = "a! " * 125 + "2, 5, 3?"
        words, pair = pairs.extract(question, "<<2*3=6>>")
        self.assertEqual((len(words), pair), (128, (0, 2)))
        self.assertIsNone(pairs.extract("extra " + question, "<<2*3=6>>"))


@unittest.skipUnless(importlib.util.find_spec("pyarrow"), "needs pyarrow")
class RowsTest(unittest.TestCase):
    def test_pinned_stream_and_override(self):
        import pyarrow as pa
        import pyarrow.parquet as pq

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(pairs.coverage, "ROOT", Path(tmp)),
            patch.object(pairs.coverage, "SOURCES", Path(tmp)),
        ):
            filename = "main/train-synthetic.parquet"
            path = Path(tmp) / "archives" / "tiny" / filename
            path.parent.mkdir(parents=True)
            table = pa.table(
                {
                    "question": ["2 9 3", "4 5", None],
                    "answer": ["<<2*3=6>>", "<<4*5=20>>", None],
                }
            )
            pq.write_table(table, path)
            pin = {
                "filename": filename,
                "row_count": 3,
                "size_bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            source = {
                "id": pairs.coverage.GSM,
                "archive_subdir": "tiny",
                "files": [pin],
            }
            manifest = {"archive_dir": "archives", "sources": [source]}
            config = Path(tmp) / "manifest.json"
            config.write_text(json.dumps(manifest), encoding="utf-8")
            expected = [(("<num>",) * 3, (0, 2))]
            self.assertEqual(list(pairs.rows()), expected)
            self.assertEqual(list(pairs.rows(str(path))), expected)
            pin["row_count"] = 4
            config.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Row count mismatch"):
                list(pairs.rows())
            path.write_bytes(b"x" * pin["size_bytes"])
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                list(pairs.rows(path))
