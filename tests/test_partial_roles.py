"""Exercise the unkeyed optional-role controls on invented readings and histories."""
from collections import Counter
from dataclasses import replace
import unittest
from unittest.mock import Mock

from experiments.owner_replay import counted_panels, items, observer, partial_roles as trial, verbs


class PartialRolesTest(unittest.TestCase):
    def setUp(self):
        sparse = Mock(frequency=Counter())
        sparse.scores.return_value = ("ask_now", None)
        self.speaker = Mock(return_value=verbs.Frame("now", 1, 2, 0, 0))
        self.full = counted_panels.Roles("now", 1, 2, 4, 3)
        self.counted = Mock(return_value=self.full)
        dictionary = Mock()
        dictionary.score.side_effect = lambda word, _: {"approved": 1, "rejected": -1}.get(word)
        self.base = items.Candidate(observer.Candidate(Mock(), sparse), self.speaker, dictionary, self.counted)

    def test_optional_box_needs_positive_evidence_for_the_other_roles(self):
        tokens = ["Ada", "tin", "5", "pins"]
        for address in (0, 4):
            reading = replace(self.full, box=address)
            self.assertIsNone(trial.resolve(tokens, reading, False)[0])
            self.assertEqual(trial.resolve(tokens, reading, True)[0], ("now", "ada", None, "pins"))
        for field, values in (("box", (None, 1, 3, -1, 5)), ("owner", (None, 0, 2, 4)),
                              ("item", (None, 0, 1, 3)), ("n", (None, 0, 1)), ("kind", (None, "other"))):
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertIsNone(trial.resolve(tokens, replace(self.full, **{field: value}), True)[0])
        # Repetition at two different addresses is not evidence of an absent role.
        self.assertIsNone(trial.resolve(["Ada", "pins", "5", "pins"], self.full, True)[0])

    def test_optional_edit_preserves_the_source_and_item(self):
        self.counted.return_value = counted_panels.Roles("now", 1, 0, 3, 2)
        chat = trial.Candidate(self.base, "combined")
        chat.reply("Ada 5 pins")
        self.assertIsNone(chat.reply("Ada clips?"))
        self.assertIsNone(chat.reply("Ada?"))
        self.speaker.return_value = verbs.Frame("review_now", 1, 0, 5, 7)
        chat.reply("Ada 9 pins I approved Bo rejected")
        self.assertEqual(chat.reply("Ada pins?"), ("The current count is 9.",
                         "“Ada 5 pins” “Ada 9 pins I approved Bo rejected”"))
        self.assertIsNone(chat.selected[0].box)
        chat.reset()
        self.assertIsNone(chat.reply("Ada pins?"))

    def test_colliding_keys_block_edits_and_answers_even_with_equal_counts(self):
        for arm in ("alternatives", "combined"):
            for n in (5, 9):
                with self.subTest(arm=arm, n=n):
                    chat = trial.Candidate(self.base, arm)
                    self.speaker.return_value = verbs.Frame("now", 1, 2, 0, 0)
                    chat.reply("Ada tin 5 pins")
                    chat.reply(f"Ada tin {n} pins")
                    self.assertEqual([r.count for r in chat.lines], [5, n])
                    self.speaker.return_value = verbs.Frame("review_now", 1, 2, 6, 8)
                    chat.reply("Ada tin 12 pins I approved Bo rejected")
                    self.assertFalse(chat.selected)
                    self.assertIsNone(chat.reply("Ada tin pins?"))
                    self.assertEqual([r.count for r in chat.lines if r], [5, n])

    def test_each_control_changes_only_its_registered_gate(self):
        alternatives = trial.Candidate(self.base, "alternatives")
        optional = trial.Candidate(self.base, "optional")
        self.counted.return_value = replace(self.full, box=4)
        self.assertIsNone(alternatives.reply("Ada has 5 pins"))
        optional.reply("Ada has 5 pins")
        self.assertIsNone(optional.reply("Ada has 9 pins"))
        self.assertEqual(optional.reply("Ada pins?")[0], "The current count is 5.")
        self.speaker.return_value = verbs.Frame("now", 1, 2, None, 0)
        self.counted.reset_mock()
        self.assertIsNone(optional.reply("Bo has 3 pins"))
        self.counted.assert_not_called()

    def test_shared_partial_and_full_names_also_require_one_match(self):
        chat = trial.Candidate(self.base, "combined")
        chat.reply("Ada tin 5 pins")
        self.counted.return_value = replace(self.full, box=0)
        chat.reply("Ada has 8 pins")
        self.assertIsNone(chat.reply("Ada tin pins?"))
        self.assertEqual(chat.reply("Ada pins?")[0], "The current count is 8.")

    def test_duplicate_losses_and_new_errors_survive_aggregate_improvement(self):
        row = dict(id=12, facts=["Ada tin 5 pins", "Ada tin 6 pins"])
        first = dict(addresses=vars(self.full), heard={"count": 5})
        second = dict(addresses=vars(self.full), heard=None)
        before, after = "+-+-????", "????+++-"
        opening = trial.gates([row], [[first, second]] * 8, "items", before)
        self.assertEqual(opening["losses"], {"duplicate": 1})
        self.assertEqual(opening["collisions"], [dict(story=12, kept_both=False, codes=before)])
        self.assertEqual(trial.changes(before, after), dict(gained=3, lost=2, new_wrong=1,
                                                            wrong_to_unscored=2, wrong_to_right=0))
        with self.assertRaises(ValueError):
            trial.gates([row], [[first, second]] * 8, "combined", after)
