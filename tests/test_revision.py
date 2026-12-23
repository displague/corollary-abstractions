"""Adversarial evidence tests use injected interpretations without reading weights."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import deferred_reader as reader
            import revision_state as state
        except ModuleNotFoundError as exc:
            if exc.name == "torch":
                raise unittest.SkipTest("needs Torch")
            raise
        cls.reader, cls.state = reader, state

    def line(self, text, units=()):
        with patch.object(self.reader, "english", return_value=set()), \
                patch.object(self.reader, "common", return_value=set()):
            return self.reader.scan(text, units)

    def rate(self, state=None, turn=1):
        f = state or self.state.Record()
        line = self.line("Three coils require 12 meters.", f.units)
        read = self.reader.Decision("pair", tuple((n, "term") for n in line.numbers), (1, 4))
        return f.proposed(line, read, turn)

    def amount(self, frame, raw, turn, *owners, action="hold"):
        line = self.line(raw, frame.units)
        read = self.reader.Decision(action, tuple(zip(line.numbers, owners)))
        return frame.proposed(line, read, turn)

    def both(self):
        return self.amount(self.rate(), "Anro has 6 coils. Liret has 6 coils.", 2, "name:anro", "name:liret")

    def test_repeated_unit_and_distinct_sources(self):
        f = self.both()
        self.assertEqual([q.unit_index for _, q in f.observations], [3, 7])
        self.assertEqual([q.span for _, q in f.observations], [(9, 10), (28, 29)])
        left, right = (f.answer(owner, "meters") for owner, _ in f.observations)
        self.assertEqual(left.value, Fraction(24))
        self.assertNotEqual(left.amount, right.amount)
        self.assertFalse(f.verifies("name:anro", "meters", right))
        self.assertFalse(f.verifies("name:anro", "meters", replace(left, value=24)))
        self.assertFalse(f.verifies("name:anro", "meters", replace(left, output=left.divisor)))
        bad = replace(f.observations[0][1], unit_index=7)
        other = replace(f, observations=(("name:anro", bad), f.observations[-1]))
        self.assertIsNone(other.answer("name:anro", "meters"))
        self.assertEqual(other.answer("name:liret", "meters"), right)

    def test_corrupted_transcript_and_labels(self):
        f = self.both()
        for sources in (f.sources[:1], ((1, "Three bags require 12 meters.", ("term", "term")), f.sources[1]),
                        (f.sources[0], (2, f.sources[1][1].replace("6", "4"), f.sources[1][2])),
                        (f.sources[0], (2, f.sources[1][1], f.sources[1][2][::-1]))):
            self.assertIsNone(replace(f, sources=sources).answer("name:liret", "meters"))

    def test_no_write_for_partial_mixed_or_invented_owners(self):
        f = self.rate()
        a, b = "name:anro", "name:liret"
        for text in ("Anro has 6 coils. Liret has 7 bags.", "Anro has 6 bags. Liret has 7 coils.",
                     "Anro has 6 coils. Liret has 7.", "Anro has 6 coils. Liret has 7 meters."):
            self.assertIsNone(self.amount(f, text, 2, a, b))
            self.assertIsNone(self.amount(f, text, 2, a))
        for who in ("assistant", "user", "group", b):
            self.assertIsNone(self.amount(f, "Anro has 5 coils.", 2, who))

    def test_disputed_rate_invalidates_old_proof_until_restatement(self):
        f = self.both()
        before = f.answer("name:anro", "meters")
        blocked = f.dispute(3, f.units, ())
        self.assertIsNone(blocked.answer("name:anro", "meters"))
        self.assertIsNone(blocked.answer("name:liret", "meters"))
        self.assertFalse(blocked.verifies("name:anro", "meters", before))
        self.assertIsNone(self.rate(blocked, 3))
        new = self.rate(blocked, 4)
        self.assertIsNone(new.rate_issue)
        now = new.answer("name:anro", "meters")
        self.assertEqual(now.value, before.value)
        self.assertEqual(now.output.turn, 4)
        self.assertFalse(new.verifies("name:anro", "meters", before))

    def test_separate_disputes_and_repair_when_prior_failed(self):
        f = self.both()
        a, b = "name:anro", "name:liret"
        state = f.dispute(3, ["coils"], [a])
        self.assertIsNone(state.answer(a, "meters"))
        self.assertEqual(state.answer(b, "meters").value, 24)
        state = state.dispute(4, f.units, ())
        repaired = self.amount(state, "Anro has 7 coils.", 5, a)
        self.assertIsNone(repaired.answer(a, "meters"))
        done = self.rate(repaired, 6)
        self.assertEqual(done.answer(a, "meters").value, 28)
        self.assertEqual(done.answer(b, "meters").value, 24)
        first = self.rate().dispute(2, ["coils"], [a])
        self.assertIsNone(first.answer(a, "meters"))
        fixed = self.amount(first, "Anro has 5 coils.", 3, a, action="revise")
        self.assertEqual(fixed.answer(a, "meters").value, 20)

    def test_rejected_changes_and_unrelated_topic(self):
        import revision_chat as chat
        from types import SimpleNamespace
        for raw in ("Anro's amount was incorrect.", "actually 7", "the coils rate is wrong.",
                    "Anro has 9 coils and 5 bags.", "Anro has 8 coils."):
            p = chat.Problems(None, SimpleNamespace(request=lambda _: False))
            p.frame = self.both()
            p.turn = 3
            self.assertIsNotNone(p.process(self.line(raw, p.frame.units), self.reader.SKIP))
            self.assertIsNone(p.frame.answer("name:anro", "meters"))
        p.frame = self.both()
        self.assertIsNone(p.process(self.line("Lirevia has 7 boats.", p.frame.units), self.reader.SKIP))
        self.assertEqual(p.frame.answer("name:anro", "meters").value, 24)


class GradingTests(unittest.TestCase):
    def test_provenance_and_tampered_labels(self):
        import revision_scores as grading
        lines, keys, seals = grading.load()
        self.assertEqual(len(seals), 18)
        self.assertEqual(grading.grade([k["answer"] for k in keys], keys)["complete"], 8)
        self.assertEqual(grading.grade([None]*len(keys), keys)["complete"], 0)
        for altered in (dict(answer=42), dict(proof=[[2, 1], [3, 2], [3, 1]]),
                        dict(proof=[[2, 1], [3, 1], [4, 2]]), dict(proof=[[2, 1], [3, 0], [3, 2]])):
            with self.assertRaises(ValueError):
                grading.validate(lines, [dict(keys[0], **altered), *keys[1:]])
        with self.assertRaises(ValueError):
            grading.validate(lines[:-1], keys)
        with self.assertRaises(ValueError):
            grading.validate(lines, [*keys[:2], dict(keys[2], answer=9), *keys[3:]])

    def test_right_number_does_not_imply_right_evidence(self):
        import revision_scores as grading
        lines, keys, _ = grading.load()
        answers = [["?"]*len(r) for r in lines]
        states = [[None]*len(r) for r in lines]
        answers[0][-1] = "I get 12 jars from 36 × 4 ÷ 12."
        states[0][-1] = ["deferred", {"claim": ["name:other", "12"], "proof": keys[1]["proof"]}]
        answers[2][-1] = "Could it be 9 jars?"
        result = grading.score(answers, states, keys)
        self.assertEqual(result["number_and_unit"], 1)
        self.assertEqual(result["verified"], [])
        self.assertEqual(result["claims"], [1])
        self.assertEqual(result["supplied_proofs"], [1])
        self.assertEqual(result["wrong_claim_owner"], [1])
        self.assertEqual(result["wrong_claim_source"], [1])
        self.assertEqual(result["unknown_unparsed_digits"], [3])
        states[0][-1][1].update(claim=["name:zevrinna", "12"], proof=keys[0]["proof"])
        self.assertEqual(grading.score(answers, states, keys)["verified"], [1])

    def test_history_group_has_all_earlier_evidence(self):
        import system_evaluation as runner
        import revision_scores as grading
        import copy
        report = runner.saved(revisions=True)
        data = report["evidence"]
        lines, keys, _ = grading.load()
        self.assertEqual(data["schema"], 3)
        self.assertEqual(len(data["results"]), 18)
        self.assertEqual(data["controls"]["latest"], grading.grade([grading.latest(r) for r in lines], keys))
        self.assertEqual(data["controls"]["latest_first_unit"]["extra"], 8)
        self.assertEqual(data["controls"]["latest_first_unit"]["correct"], 16)
        for name, scores in data["results"].items():
            self.assertEqual(scores["revisions"]["numeric"]["total"], 24)
            self.assertEqual(sum(g["histories"] for g in report["costs"][name]["groups"].values()), 1964)
        corrupted = copy.deepcopy(data)
        corrupted["results"]["expanded"]["reply_hashes"]["scripts"] = "changed"
        with self.assertRaises(ValueError):
            runner.check_retention(corrupted)
