"""Exercise the assertion veto with independent readings and an opened replay."""
from collections import Counter
import json
import unittest
from unittest.mock import Mock

from experiments.owner_replay import counted_panels, items, observer, observer_model, verbs, veto


class VetoTest(unittest.TestCase):
    def setUp(self):
        self.panel = Mock(return_value=observer_model.Reading("assert", 1, 0, 0, 2))
        self.sparse = Mock(frequency=Counter())
        self.sparse.scores.return_value = ("now", "assert")
        self.speaker = Mock(return_value=verbs.Frame("now", 1, 2, 0, 0))
        self.counted = Mock(return_value=counted_panels.Roles("now", 1, 2, 4, 3))
        dictionary = Mock()
        dictionary.score.side_effect = lambda word, _: {"approved": 1, "rejected": -1}.get(word)
        self.base = items.Candidate(observer.Candidate(self.panel, self.sparse),
                                    self.speaker, dictionary, self.counted)

    def test_panel_only_admits_assert_and_preserves_earlier_evidence(self):
        chat = veto.Candidate(self.base, "panel")
        chat.reply("Ada tin 5 pins")
        prior = chat.heard
        self.assertEqual(prior.count, 5)
        for act in (None, "edit", "report", "deny", "maybe"):
            with self.subTest(act=act):
                self.panel.return_value = observer_model.Reading(act, 1, 0, 0, 2)
                self.assertIsNone(chat.reply("Ada tin 7 pins"))
                self.assertIsNone(chat.heard)
                self.assertIsNone(chat.lines[-1])
        self.assertEqual([r for r in chat.lines if r], [prior])
        self.counted.assert_called_once()
        self.sparse.scores.assert_not_called()
        self.sparse.scores.return_value = ("ask_now", None)
        self.assertEqual(chat.reply("Ada tin pins?")[0], "The current count is 5.")

    def test_sparse_uses_act_alone_and_still_requires_roles(self):
        chat = veto.Candidate(self.base, "sparse")
        for act in (None, "unconfirmed", "edit"):
            self.sparse.scores.return_value = ("now", act)
            self.assertIsNone(chat.reply("Ada tin 5 pins"))
        self.sparse.scores.return_value = ("other", "assert")
        chat.reply("Ada tin 5 pins")
        self.assertEqual(chat.heard.count, 5)
        self.counted.return_value = counted_panels.Roles("now", 1, None, 4, 3)
        self.assertIsNone(chat.reply("Ada tin 7 pins"))
        self.assertIsNone(chat.heard)
        self.panel.assert_not_called()

    def test_neither_veto_promotes_other_or_intercepts_review(self):
        for arm in ("sparse", "panel"):
            chat = veto.Candidate(self.base, arm)
            self.speaker.return_value = verbs.Frame("now", 1, 2, 0, 0)
            chat.reply("Ada tin 5 pins")
            self.panel.reset_mock()
            self.sparse.scores.reset_mock()
            for act in ("other", None):
                self.speaker.return_value = verbs.Frame(act, 1, 2, 0, 0)
                self.assertIsNone(chat.reply("Ada tin 7 pins"))
            self.speaker.return_value = verbs.Frame("review_now", 1, 2, 6, 8)
            chat.reply("Ada tin 9 pins I approved Bo rejected")
            self.assertEqual(chat.selected[0].count, 9)
            self.assertEqual([i for i, _ in chat.selected[0].evidence], [1, 4])
            self.panel.assert_not_called()
            self.sparse.scores.assert_not_called()

    def test_reference_replaces_all_three_native_panels(self):
        factory = Mock(return_value=self.base)
        factory.return_value.reader = self.speaker.reference
        factory.return_value.counted = self.counted.reference
        chat = veto.make(factory, "panel", reference=True)
        factory.assert_called_once_with("reference")
        self.assertIs(chat.panel, self.panel.reference)
        self.assertIs(chat.counted, self.counted.reference)
        self.assertIs(chat.reader, self.speaker.reference)

    def test_replay_keeps_hidden_insertions_separate_from_spoken_errors(self):
        result = json.loads((veto.learn.ROOT/"results"/"veto.json").read_bytes())
        cohorts = (result["verbs"], result["initial_facts"])
        self.assertEqual(veto.summary(cohorts, result["scripts"]), result["summary"])
        for cohort in cohorts:
            before = cohort["methods"]["combined"]["scores"]["codes"]
            for arm in ("sparse", "panel"):
                row = cohort["methods"][arm]
                codes = row["scores"]["codes"]
                self.assertEqual(row["attempts"], len(codes)-codes.count("?"))
                self.assertEqual(row["versus_combined"], veto.partial_roles.changes(before, codes))
        methods = result["summary"]["methods"]
        self.assertEqual(methods["sparse"]["rejected_insertions"], 0)
        self.assertEqual(methods["sparse"]["lost"], 0)
        self.assertTrue(methods["sparse"]["denial_inserted"])
        self.assertEqual(methods["panel"]["lost"], 18)
        self.assertEqual(methods["panel"]["rejected_insertions"], 2)
        self.assertTrue(methods["panel"]["denial_inserted"])
