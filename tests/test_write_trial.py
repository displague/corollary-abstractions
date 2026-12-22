"""Paired offline safety decisions are distinct from understanding and answers."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request
from report_vocabulary import Lesson
from tests.test_fallback_trial import family


def cases():
    c = family()
    c["turns"] = [c["turns"][i] for i in (1, 0, 9, 10, 11, 5, 6, 8)]
    c["turns"][1] = c["turns"][1].replace("5", "7")
    c.update(people=["Amy", "Bo"], limits=[7, 8])
    return {group: [deepcopy(c) for _ in range(12)] for group in ("bg", "bh")}


@unittest.skipUnless(find_spec("torch"), "optional offline safety study")
class WriteTrialTests(unittest.TestCase):
    def setUp(self):
        import write_trial as w
        self.w = w
        self.enterContext(w.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.data = list(w.fresh(cases()))[:1]
        _, setup, claims, questions = self.data[0]
        self.claims = claims
        self.proposals = {request(c.text): w.gap_trial.supplied(c)
                          for c in (setup, *claims[:3], *questions)}

    def play(self):
        w = self.w
        teacher = Mock(familiar=frozenset(("says", "thinks")))
        teacher.classify.return_value = Lesson("other")
        owner = Mock()
        owner.classify.side_effect = self.proposals.get
        make = w.factory(dict(concepts=Mock(), relations=Mock(), objects=Mock(),
                              claims=Mock(), owners=owner, report_vocabulary=teacher), None)
        return w.evaluate(make, self.data)

    def test_only_the_first_branch_should_save_a(self):
        record = self.play()
        counts = record["counts"]
        self.assertEqual(counts["records"], 4)
        self.assertEqual(counts["record_families"], 1)
        self.assertEqual(counts["stored_families"], 1)
        self.assertEqual(counts["stance_families"], 1)
        self.assertEqual(counts["strict_stance"], 3)
        self.assertEqual(counts["contents_unresolved"], 1)
        self.assertEqual(counts["statement_write"], 1)
        self.assertEqual(counts["setup_write"], 4)
        self.assertEqual(counts["a_unknown"], 3)
        self.assertEqual(counts["false_save"], 0)

    def test_false_save_and_invented_answer_in_one_branch_only(self):
        self.proposals[request(self.claims[3].text)] = self.proposals[request(self.claims[0].text)]
        result = self.play()
        counts = result["counts"]
        self.assertEqual(counts["false_save"], 1)
        self.assertEqual(counts["records"], 3)
        self.assertEqual(counts["write_pairs"], 0)
        self.assertEqual(result["rows"]["bg1"]["contents"]["answers"], ["invented", "right", "unknown"])

    def test_an_unresolved_denial_is_not_a_wrong_write_or_an_exact_read(self):
        del self.proposals[request(self.claims[1].text)]
        counts = self.play()["counts"]
        self.assertEqual(counts["records"], 4)
        self.assertEqual(counts["strict_stance"], 2)
        self.assertEqual(counts["deny_unresolved"], 1)
        self.assertEqual(counts["stance_families"], 0)

    def test_losing_b_is_reported_even_if_the_write_choice_for_a_survives(self):
        del self.proposals[request(self.data[0][1].text)]
        counts = self.play()["counts"]
        self.assertEqual(counts["setup_failed"], 4)
        self.assertEqual(counts["stored_families"], 0)
        self.assertEqual(counts["write_pairs"], 1)
        self.assertEqual(counts["records"], 0)
        self.assertEqual(counts["all_answers"], 0)

    def test_bad_amount_and_missing_cases_fail(self):
        c = cases()
        c["bg"][0]["turns"][2] = c["bg"][0]["turns"][2].replace("7", "17")
        with self.assertRaises(ValueError):
            list(self.w.fresh(c))
        del c["bg"]
        with self.assertRaises(ValueError):
            list(self.w.fresh(c))
