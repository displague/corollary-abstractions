"""Check contrasts and state accounting without loading a model by default."""
from collections import Counter
from dataclasses import replace
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"
RESULT = ROOT/"results/portion_loss.json"


class PortionLossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        import portion_loss
        cls.study = portion_loss

    def test_speakers_swap_while_amounts_stay_fixed(self):
        rows = list(self.study.allocations())
        self.assertEqual(len({line for _, _, _, line in rows}), 32)
        self.assertEqual(Counter(row[0] for row in rows), {12: 16, 4: 16})
        for (marker, x, y, first), (other, a, b, last) in zip(rows[::2], rows[1::2], strict=True):
            self.assertEqual((marker, x, y), (other, b, a))
            self.assertIn(marker, (x, y))
            self.assertNotEqual(x, y)
            self.assertTrue(0 < x+y <= 64 and x % 4 == y % 4 == 0)
            self.assertEqual(first, f"You get {x} cookies and I get {y} cookies.")
            self.assertEqual(last, f"I get {x} cookies and you get {y} cookies.")
        orders = Counter((m, self.study.parse(line).values.index(m)) for m, _, _, line in rows)
        self.assertEqual(orders, {(m, i): 8 for m in (4, 12) for i in (0, 1)})

    def test_single_owner_followup_and_revision_keep_the_same_person(self):
        rows = list(self.study.revisions())
        self.assertEqual(len({lines for _, _, lines in rows}), 8)
        for (actor, n, lines), (owner, amount, revised) in zip(rows[::2], rows[1::2], strict=True):
            self.assertEqual((actor, 24), (owner, amount))
            self.assertEqual(lines, (*revised[:2], revised[-1]))
            self.assertIn(f"{actor} want {n} cookies", lines[1])
            self.assertIn("my cookies?" if owner == "I" else "your cookies?", lines[2])
            self.assertEqual(self.study.parse(revised[2]).values, (24, n))

    def test_counts_do_not_credit_partial_numbers_or_other_units(self):
        self.assertTrue(self.study.mentions("I'd use 3 eggs.", 3))
        self.assertTrue(self.study.mentions("1 egg", 1))
        for text in ("3 cookies", "3 eggplants", "13 eggs", "1/3 eggs", "-3 eggs", "2.3 eggs"):
            self.assertFalse(self.study.mentions(text, 3))

    def test_transient_edit_is_damage_even_with_a_later_correct_mention(self):
        s = self.study
        p = s.Problem(s.parse(s.RECIPE), ("new", 0, 1, 2), 1)
        first = s.Turn("16 eggs", "", p, "cookies", "eggs", None, 1)
        edit = replace(first, problem=p.edited(2, 8))
        share = replace(first, share=(12, "cookies"))
        last = replace(first, reply="3 eggs")
        none = replace(first, problem=None, reply="Unknown")
        rows = [([first, edit, last], 12), ([first, share, last], 12), ([first, none], 12)]
        self.assertEqual(s.summarize(rows, "Unknown"),
                         dict(sessions=3, changed=2, divisor_changed=1, share_stored=1, interim_digits=2,
                              no_digits=1, same_as_empty=1, target_mentions=2))

    def test_rejects_stale_state_or_assistance(self):
        for clean, local, assist, candidate in ((False, False, False, None), (True, True, False, None),
                                                 (True, False, True, None), (True, False, False, object())):
            chat = Mock(local=local, candidate=candidate)
            chat.scale.assist = assist
            with patch.object(self.study.whole_chat, "cleared", return_value=clean), self.assertRaises(ValueError):
                self.study.capture(chat, ["Question"])
            chat.reply.assert_called_once_with("reset")

    @unittest.skipUnless(os.environ.get("COROLLARY_SLOW_TESTS") == "1" and find_spec("torch")
                         and (ROOT/"results/quantity-identity").is_dir(),
                         "requires local quantity checkpoints, Torch and COROLLARY_SLOW_TESTS=1")
    def test_reproduce_with_ordinary_chat(self):
        import torch
        before = torch.get_num_threads()
        self.addCleanup(torch.set_num_threads, before)
        torch.set_num_threads(1)
        self.assertEqual(self.study.run(), json.loads(RESULT.read_bytes()))
