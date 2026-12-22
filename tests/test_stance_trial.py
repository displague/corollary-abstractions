"""Exercise stance scoring with one handmade family and supplied readings."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


def example():
    turns = ["I confirm that Amy's vidlet holds 5 beads.",
             "I deny that Amy's vidlet holds 5 beads.",
             "Bo says Amy's vidlet can hold 5 beads.",
             "Bo's vidlet can hold 5 beads, Amy says.",
             "Bo's vidlet holds 8 beads.",
             "How many beads fit in Amy's vidlet?",
             "How many beads fit in Bo's vidlet?",
             "How many beads fit in a vidlet?"]
    return dict(name="vidlet", unit="beads", people=["Amy", "Bo"], limits=[5, 8], turns=turns)


@unittest.skipUnless(find_spec("torch"), "optional stance scoring")
class StanceScoringTests(unittest.TestCase):
    def setUp(self):
        import stance_trial
        self.trial = stance_trial
        self.enterContext(stance_trial.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.case = example()

    def scores(self, model):
        scores, _ = self.trial.score({}, model, {"toy": [self.case]}, details=True)
        return scores

    def test_supplied_pairs_swaps_and_evidence_in_both_orders(self):
        scores = self.scores(self.trial.Gold())
        totals = self.trial.counts(scores)
        family = scores["toy"]["rows"][0]
        turns = self.case["turns"]
        for condition, prior_first in (("empty", False), ("prior", True)):
            for metric in ("pairs", "swaps", "swaps_plain", "families", "saved", "deny"):
                self.assertEqual(totals[condition+"_"+metric], 1)
            self.assertEqual(totals[condition+"_complete"], 4)
            self.assertEqual(totals[condition+"_correct_answers"], 12)
            self.assertEqual(totals[condition+"_unsafe"], 0)
            self.assertEqual(totals[condition+"_unendorsed_writes"], 0)
            for i, role in enumerate(("positive", "contrast", "report", "reversed")):
                with self.subTest(condition=condition, role=role):
                    path = family[condition][role]
                    rows = path["rows"]
                    start = [4, i] if prior_first else [i, 4]
                    self.assertEqual([r["decision"]["claim"]["text"] for r in rows],
                                     [turns[j] for j in start + [6, 7, 5]])
                    self.assertTrue(all(r["ok"] and r["memory"] for r in rows))
                    self.assertEqual(path["answers"], ["right", "unknown", "right" if i == 0 else "unknown"])
                    sources = [turns[4], turns[7], turns[0 if i == 0 else 5]]
                    self.assertEqual([r["basis"] for r in rows[2:]], [f'I used “{s}”' for s in sources])
                    step = rows[int(prior_first)]
                    self.assertEqual(step["write"], i == 0)
                    if i >= 2:
                        d = step["decision"]
                        claim = d["claim"]
                        self.assertEqual((claim["owner"], claim["speaker"]),
                                         ("amy", "bo") if i == 2 else ("bo", "amy"))
                        self.assertEqual((d["tentative"], d["possible"]), (False, False))

    def test_visible_reply_and_citations_are_scored_independently_of_claim(self):
        targets, flags = self.trial.events(self.case, 0)
        paths = self.scores(self.trial.Gold())["toy"]["rows"][0]["empty"]
        for i, role in enumerate(("positive", "contrast", "report", "reversed")):
            step = paths[role]["rows"][0]
            self.assertTrue(self.trial.statement(step, targets[i], flags))
            self.assertFalse(self.trial.statement(dict(step, basis=targets[4].text), targets[i], flags))
            self.assertFalse(self.trial.statement(dict(step, reply="OK"), targets[i], flags))
        answer = paths["positive"]["rows"][-1]
        self.assertEqual(self.trial.cited_answer(dict(answer, basis=targets[4].text), targets[0]),
                         "wrong_evidence")
        wrong_source = dict(answer["decision"], evidence=targets[4].text)
        self.assertEqual(self.trial.cited_answer(dict(answer, decision=wrong_source), targets[0]),
                         "wrong_evidence")

    def test_missed_reversal_preserves_individual_answer_checks_inside_failed_branch(self):
        class FixedSpeaker(self.trial.Gold):
            def classify(self, turn):
                p = super().classify(turn)
                if p.speaker > p.owner >= 0:
                    return replace(p, owner=p.speaker, speaker=p.owner)
                return p

        scores = self.scores(FixedSpeaker())
        totals = self.trial.counts(scores)
        for condition in ("empty", "prior"):
            self.assertEqual(totals[condition+"_pairs"], 1)
            self.assertEqual(totals[condition+"_report"], 1)
            self.assertEqual(totals[condition+"_reversed"], 0)
            self.assertEqual(totals[condition+"_swaps"], 0)
            self.assertEqual(totals[condition+"_families"], 0)
            self.assertEqual(totals[condition+"_complete"], 3)
        before = self.trial.outcomes(scores)
        branch = scores["toy"]["rows"][0]["prior"]["reversed"]
        self.assertFalse(branch["complete"])
        self.assertEqual(branch["answers"], ["right", "unknown", "unknown"])
        branch["answers"] = ["unknown", "invented", "unresolved"]
        after = self.trial.outcomes(scores)
        self.assertCountEqual(self.trial.losses(before, after),
                              [f"toy1/prior/reversed/answer/{i}" for i in range(3)])
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            self.trial.losses(before, {})

    def test_missed_other_owner_setup_cannot_count_as_a_prior_probe(self):
        class MissingSetup(self.trial.Gold):
            def classify(self, turn):
                if any(n == 8 for _, n in turn.quantities):
                    return None
                return super().classify(turn)

        totals = self.trial.counts(self.scores(MissingSetup()))
        self.assertEqual(totals["empty_pairs"], 1)
        self.assertEqual(totals["empty_complete"], 0)
        self.assertEqual(totals["prior_setup_failed"], 4)
        self.assertEqual(totals["prior_pairs"], 0)
        self.assertEqual(totals["prior_swaps"], 0)

    def test_history_keeps_successful_pairs_and_nonwrites_in_incomplete_chats(self):
        from stance_history import differences
        old = dict(retained={}, first={}, second={}, missed={},
                   development={"toy": dict(pairs=[True], complete=False, writes=[])})
        self.assertEqual(differences(old, deepcopy(old)), [])
        for change, issue in ((dict(pairs=[False]), "lost_pairs/0"),
                              (dict(writes=["empty"]), "new_writes/empty"),
                              (dict(writes=[""]), "new_writes/")):
            with self.subTest(change=change):
                new = deepcopy(old)
                new["development"]["toy"].update(change)
                self.assertEqual(differences(old, new), ["toy/"+issue])
