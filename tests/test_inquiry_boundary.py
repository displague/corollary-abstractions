"""Synthetic checks of the turn marker, with no checkpoints or data files."""
from dataclasses import replace
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inquiry_boundary
        cls.mod = inquiry_boundary

    def setUp(self):
        chat = self.mod.chat
        panel = self.panel = Mock(mode="words", models=(), quorum=False)
        panel._decide.return_value = 19, self.mod.arithmetic.Program(self.mod.arithmetic.Op.ADD, 0, 1)
        self.base = chat.study.chat.typed.Strategy("words", None, None, panel, None)
        method = chat.study.Method("overlap", self.base, {}, (), None, None)
        self.policy = chat.Policy("probe", method, lambda source, query: True)
        self.history = ["6 bells 13 gongs", "8 bowls and 9 jugs"]
        self.raw = "Important. How many bells and gongs?"
        self.options = list(chat.study.observations(self.history, self.raw))

    def test_only_the_offset_changes_when_the_selected_message_has_no_period(self):
        seen = []
        for split, expected in (("inferred", 5), ("turn", 4), ("zero", 0)):
            attempt = self.mod.Attempt(self.policy, split)
            selected, program = attempt.resolve(self.raw, self.options)
            self.assertEqual(selected[0], 2)
            self.assertEqual(program, self.panel._decide.return_value[1])
            text, offset = self.panel._decide.call_args.args[0]
            seen.append(text)
            self.assertEqual(text.values, (6, 13))
            self.assertEqual(offset, expected)
            self.assertEqual(attempt.offsets, [(5, 4, expected)])
            self.assertIs(attempt.policy, self.base)
        self.assertEqual(seen, [seen[0]]*3)

    def test_no_extra_call_after_gate_or_projection_rejection(self):
        closed = replace(self.policy, permit=lambda s, q: False)
        guarded = replace(self.policy, reject_new=True, hide_echo=True)
        for policy, query, stage in ((closed, self.raw, "rejected"),
                                     (guarded, "What if 12 bells?", "excluded amount"),
                                     (guarded, "6?", "no program")):
            attempt = self.mod.Attempt(policy, "turn")
            self.assertIsNone(attempt.resolve(query, self.options))
            self.assertEqual(attempt.decision["stage"], stage)
            self.assertIs(attempt.policy, self.base)
        self.panel._decide.assert_not_called()

    def test_query_operand_cannot_replace_a_source_and_policy_survives_error(self):
        attempt = self.mod.Attempt(self.policy, "turn")
        self.panel._decide.return_value = 10, self.mod.arithmetic.Program(self.mod.arithmetic.Op.ADD, 0, 2)
        self.assertIsNone(attempt.resolve("Add 4 bells", self.options))
        self.assertIs(attempt.policy, self.base)
        self.panel._decide.side_effect = RuntimeError("broken panel")
        with self.assertRaisesRegex(RuntimeError, "broken panel"):
            attempt.resolve(self.raw, self.options)
        self.assertIs(attempt.policy, self.base)

    def test_unsupported_number_can_change_even_with_identical_coverage(self):
        def cases(early, values):
            rows = [dict(replies=[early, str(n)]) for n in values]
            return dict(rows=rows, values=values)
        keys = [dict(value=v) for v in (3, 5, None, None)]
        prior = cases("ok", [3, None, Fraction(12), None])
        replay = cases("changed", [6, 5, Fraction(9), None])
        result = self.mod.compare(prior, replay, keys)
        self.assertEqual(result["gained"], [2])
        self.assertEqual(result["lost"], [1])
        self.assertEqual(result["changed_unsupported"], [dict(id=3, before="12", after="9")])
        self.assertEqual(result["changed_final"], [1, 2, 3])
        self.assertEqual(result["changed_earlier"], [[i, 1] for i in range(1, 5)])
