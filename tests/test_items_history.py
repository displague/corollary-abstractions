"""The address supplied by a reader must survive editing, asking and reset."""
from collections import Counter
import unittest
from unittest.mock import Mock

from experiments.owner_replay import counted_panels, items, observer, verbs


class ItemsTest(unittest.TestCase):
    def setUp(self):
        sparse = Mock(frequency=Counter())
        sparse.scores.return_value = ("ask_now", "ask")
        prior = observer.Candidate(Mock(), sparse)
        self.role = Mock(return_value=counted_panels.Roles("now", 1, 2, 4, 3))
        self.speaker = Mock()
        dictionary = Mock()
        dictionary.score.side_effect = lambda w, _: {"approved": 1, "disputed": -1}.get(w)
        self.chat = items.Candidate(prior, self.speaker, dictionary, self.role)
        self.tell = self.chat.reply
        self.speaker.return_value = verbs.Frame("now", 1, 2, 0, 0)

    def review(self, word, item):
        self.speaker.return_value = verbs.Frame("review_now", None, None, 6, 8)
        return self.tell(f"Ada tin 19 {item} I {word} Bo disputed")

    def test_selective_replacement_and_provenance(self):
        self.tell("Ada tin 5 pins")
        self.tell("Ada tin 8 clips")
        self.review("disputed", "pins")
        self.review("approved", "clips")
        self.assertEqual(self.tell("Ada tin pins?"), ("The current count is 5.", "“Ada tin 5 pins”"))
        self.assertEqual(self.tell("Ada tin clips?"), (
            "The current count is 19.", "“Ada tin 8 clips” “Ada tin 19 clips I approved Bo disputed”"))
        self.assertIsNone(self.tell("Ada tin clips pins?"))
        self.chat.reset()
        self.assertIsNone(self.tell("Ada tin clips?"))
        self.assertIsNone(self.chat.judgment)

    def test_no_matching_source_does_not_authorize_an_insert(self):
        self.tell("Ada tin 5 pins")
        self.review("approved", "clips")
        self.review("unknown", "pins")
        self.assertIsNone(self.tell("Ada tin clips?"))
        self.assertIsNone(self.tell("Ada tin?"))
        self.assertEqual(self.tell("Ada tin pins?")[0], "The current count is 5.")

    def test_no_silent_overwrite_or_delegation(self):
        self.tell("Ada tin 5 pins")
        for s in ("Ada tin 17 pins", "Ada tin -3 pins", "Ada tin 7 pins 3 coins"):
            self.assertIsNone(self.tell(s))
        self.role.return_value = counted_panels.Roles("now", 1, 2, 2, 3)
        self.assertIsNone(self.tell("Ada tin 8 clips"))
        self.speaker.return_value = verbs.Frame("now", 1, 2, None, 0)
        self.assertIsNone(self.tell("Ada tin 6 clips"))
        self.assertEqual(self.role.call_count, 3)
        self.assertEqual(self.tell("Ada tin pins?")[0], "The current count is 5.")

    def test_no_unregistered_method(self):
        with self.assertRaises(ValueError):
            items.Candidate(None, None, None, None, "layered")
