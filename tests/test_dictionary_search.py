"""Retrieval controls without downloads or inference."""
import json
from pathlib import Path
import unittest

from experiments import dictionary_search as search


class DictionaryTests(unittest.TestCase):
    def test_no_word_overlap_gives_equal_scores_and_id_order(self):
        score = search.bm25(["Ada warned Max.", "Max warned Ada.", "The volume."])
        self.assertEqual(search.rank(score("void")), [0, 1, 2])
        passive = score("Max was warned by Ada.")
        self.assertEqual(passive[0], passive[1])
        self.assertGreater(passive[0], passive[2])
        self.assertEqual(search.rank(score("volume"))[0], 2)

    def test_only_top_ten_contribute_to_fusion(self):
        self.assertEqual(search.fused([1, 0], [0, 1]), [0, 1])
        self.assertEqual(search.fused([0, 1, 2], [2, 1]), [2, 1, 0])
        self.assertEqual(search.fused(list(range(15)), []), list(range(10)))

    def test_published_ranks_and_role_margins_are_consistent(self):
        path = Path(__file__).resolve().parents[1]/"experiments/results/dictionary_search.json"
        report = json.loads(path.read_bytes())
        self.assertEqual(report["revision"], search.REVISION)
        probes = search.SCIENCE + search.MATH
        self.assertEqual(len(probes), len(report["targets"]))
        self.assertEqual({sid for sid, _ in probes}, set(report["targets"]))
        for key, totals in report["metrics"].items():
            ranks = []
            for sid, row in report["targets"].items():
                place = row[key]["rank"]
                self.assertEqual(place == 1, sid == row[key]["first"])
                ranks.append(place)
            self.assertEqual(totals, dict(first=ranks.count(1),
                                          five=sum(1 for r in ranks if r and r <= 5)))
        trial = report["reversals"]
        self.assertEqual(set(trial["margins"]), set(search.VERBS))
        for key in ("dense", "bm25"):
            margins = [pair[key] for pair in trial["margins"].values()]
            self.assertTrue(all(len(pair) == 2 for pair in margins))
            self.assertEqual(trial[key]["strict_pairs"], sum(min(pair) > 0 for pair in margins))
            self.assertEqual(trial[key]["ties"], sum(pair.count(0) for pair in margins))
