"""Offline inquiry controls with synthetic inputs. No external data or model files."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class InquiryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inquiry_reader
        cls.reader = inquiry_reader
        cls.fit = inquiry_reader.fit
        cls.chat = inquiry_reader.chat

    def test_curriculum_balances_amounts_punctuation_and_shared_names(self):
        def ending(words):
            return words[-1] if words[-1] in (".", "?") else None

        examples = list(self.fit.lessons())
        common = self.fit.dictionary(examples)
        self.assertFalse(any(self.fit.reader.number(w) is not None for w in common))
        self.assertTrue(all(name.lower() not in common for *_, speaker, other in examples
                            for name in (speaker, other)))
        shared = Counter()
        kinds = Counter()
        for yes, no in zip(examples[::2], examples[1::2], strict=True):
            self.assertEqual((yes[3], no[3]), (1, 0))
            self.assertEqual((yes[0], yes[4:]), (no[0], no[4:]))
            kinds[yes[0]] += 1
            for a, b in zip(yes[1:3], no[1:3], strict=True):
                self.assertEqual(ending(a), ending(b))
            digits = [tuple(w for w in row[1] if w.isdigit()) for row in (yes, no)]
            self.assertEqual(len(set(digits[0])), 2)
            self.assertEqual(digits[0], digits[1])
            for _, source, question, y, *_ in (yes, no):
                words, _ = self.fit.prepared(source, question, common, "ordered")
                shared[y] += "<shared>" in words
        self.assertEqual(kinds, {k: 480 for k in self.fit.KINDS})
        self.assertEqual(shared[0], shared[1])
        self.assertTrue(0 < shared[1] < len(examples)//2)

    def test_order_and_name_ablation_remove_distinct_contrasts(self):
        def inputs(source, query, arm="ordered"):
            words, _ = self.fit.prepared(self.fit.tokens(source), self.fit.tokens(query),
                                         {"asked", "did", "sell", "and"}, arm)
            return words
        a, b = "Nia did sell 14 and 37", "Did Nia sell 14 and 37"
        q, other = "Nia asked", "Sam asked"
        self.assertEqual(inputs(a, q), inputs("Ava did sell 8 and 5", "Ava asked"))
        self.assertNotEqual(inputs(a, q), inputs(b, q))
        self.assertNotEqual(inputs(a, q), inputs(a, other))
        self.assertEqual(inputs(a, q, "bag"), inputs(b, q, "bag"))
        self.assertNotEqual(inputs(a, q, "bag"), inputs(a, other, "bag"))
        self.assertEqual(inputs(a, q, "anonymous"), inputs(a, other, "anonymous"))
        self.assertNotEqual(inputs(a, q, "anonymous"), inputs(b, q, "anonymous"))
        both = "Sam watched. Nia did sell 14 and 37"
        self.assertNotEqual(inputs(both, q), inputs(both, other))
        self.assertEqual(inputs(both, q, "bag"), inputs(both, other, "bag"))

    def test_auxiliary_uses_annotation_and_matches_alphabetic_length(self):
        def token(i, word, misc="_"):
            return f"{i}\t{word}\t"+"\t".join(["_"]*7+[misc])
        direct = "SpaceAfter=No|Cxn=Interrogative-Polar-Direct"
        data = "\n\n".join(("\n".join((token(1, "Did", direct), token(2, "Ziv"))),
                            "\n".join((token(1, "Ziv"), token(2, "did"), token(3, "?"))),
                            token(1, "Really", direct))).encode()
        with patch.object(Path, "read_bytes", return_value=data), \
                patch.dict(self.fit.ewt.PINS, train=sha256(data).hexdigest()):
            rows, counts = self.fit.questions({"did"})
        self.assertEqual((counts["marked"], counts["no_mark"], counts["used"]), (2, 2, 1))
        self.assertEqual(rows, [(("<ewt>", "did", "<other>"), 0, [0]*3),
                                (("<ewt>", "<other>", "did"), 1, [0]*3)])

    def test_majority_single_vote_and_boundary_token_budget(self):
        vote = Mock(return_value=[True, False, True])
        gate = self.reader.Gate("ordered", frozenset(), vote)
        source, query = ("Nia",)*94, ("Nia",)
        self.assertFalse(gate(source, query*2))
        vote.assert_not_called()
        self.assertTrue(gate(source, query))
        vote.assert_called_once_with(("<shared>",)*94+("<request>", "<shared>"))
        self.assertFalse(replace(gate, single=1)(source, query))
        for bad in ([True, True], [True, True, 1], [True]*4):
            vote.return_value = bad
            with self.assertRaisesRegex(ValueError, "panel"):
                gate(source, query)

    def test_projection_controls_rejection_and_hiding_independently(self):
        policy = self.chat.controls({"overlap": Mock()})["project"]

        def project(text, **kwargs):
            return self.chat.projection(replace(policy, **kwargs), text, (37, 14))

        self.assertEqual(project("About 37 and 14?"), "About   and  ?")
        self.assertEqual(project("About 37?", hide_echo=False), "About 37?")
        self.assertIsNone(project("37 or 19?"))
        self.assertEqual(project("37 or 19?", reject_new=False), "  or 19?")
        for bad in ("-14", "37.14", "37/14", "14%"):
            self.assertIsNone(project(bad, reject_new=False))
            self.assertIsNone(project(bad, hide_echo=False))

    def test_rank_once_then_record_refusal_without_trying_other_turns(self):
        raw = "Any tins?"
        history = ("14 tins and 37 bags", "3 tins and 6 lids")
        rows = list(self.chat.study.observations(history, raw))
        gate = Mock(return_value=False)
        attempt = self.chat.Attempt(self.chat.Policy("probe", Mock(), gate, reject_new=True))
        with patch.object(self.chat.study.Attempt, "resolve") as program:
            self.assertIsNone(attempt.resolve(raw, rows))
            gate.assert_called_once_with(self.fit.tokens(history[1]), self.fit.tokens(raw))
            self.assertEqual(attempt.decision, dict(distance=1, allowed=False, stage="rejected"))
            attempt.reset()
            self.assertIsNone(attempt.decision)
            gate.return_value = True
            self.assertIsNone(attempt.resolve("Any tins and bags for 19?", rows))
            self.assertEqual(attempt.decision, dict(distance=2, allowed=True, stage="excluded amount"))
            program.assert_not_called()
            gate.return_value = 1
            with self.assertRaisesRegex(ValueError, "binary"):
                attempt.resolve(raw, rows)
