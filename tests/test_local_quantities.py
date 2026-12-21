"""Only source-backed, distinct quantities can form a local ratio proposal."""

import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from quantity_literals import parse
import local_quantities as local
from dialogue import Chat


class InterpretTests(unittest.TestCase):
    story = "We need 32 steel rings. Each 8 rings require 3 meters of wire. How much wire?"
    facts = dict(kind="proportional", input_unit="steel rings", output_unit="meters of wire",
                 whole=32, given_output=3, group_size=8)

    def test_quoted_units_and_numbers(self):
        text = parse(self.story)
        proposal = local.decode(json.dumps(self.facts), text)
        self.assertEqual(proposal.program, ("new", 0, 2, 1))
        self.assertEqual(proposal.target, 2)
        for change in (dict(whole=13), dict(group_size=32), dict(group_size=0),
                       dict(output_unit="feet of wire"), dict(given_output=True),
                       dict(kind="other"), dict(amount=5), dict(input_unit="meters"),
                       dict(input_unit="steel")):
            with self.subTest(change):
                self.assertIsNone(local.decode(json.dumps(self.facts | change), text))
        self.assertIsNone(local.decode(json.dumps(self.facts), parse(self.story.replace("8 rings", "8 cups"))))
        self.assertIsNone(local.decode(json.dumps(self.facts), parse(self.story.replace("8 rings", "8 toy rings"))))

    def test_currency_requires_matching_literal(self):
        raw = "32 steel rings. A set of 8 rings costs £3. How much for the order?"
        text = parse(raw)
        answer = json.dumps(self.facts | {"output_unit": "pounds"})
        self.assertEqual(local.decode(answer, text, raw).target, 2)
        for other in ("€3", "£32", "3"):
            self.assertIsNone(local.decode(answer, text, raw.replace("£3", other)))

    @patch("local_quantities.local.request")
    def test_alternative_must_be_present(self, request):
        import local_imagination
        raw = "Would you rather make 6 or 8 rings?"
        for value, ok in ((8, True), (6, True), (7, False), (True, False)):
            request.return_value = json.dumps(dict(kind="pick_an_option", selection=value, unit="rings"))
            result = local_imagination.alternatives(raw, parse(raw), "")
            self.assertEqual(bool(result), ok)
        request.return_value = json.dumps(dict(kind="pick_an_option", selection=6, unit=""))
        self.assertEqual(local_imagination.alternatives(raw, parse(raw), "").amount, 6)

    @patch("local_quantities.local.request")
    def test_local_can_supply_a_reading_without_torch(self, request):
        request.return_value = json.dumps(self.facts)
        c = Chat(local=True, weights=Path("no-models/dummy.pt"))
        result = c.reply(self.story)
        self.assertIn("Local reading", result)
        self.assertIn("12 meters of wire", result)
        self.assertIn("32 × 3 ÷ 8", c.reply("why?"))
        self.assertEqual(c.problems.problem.text.values, (32, 8, 3))
        self.assertNotIn("tools", request.call_args.args[0])
        c.reply("reset")
        self.assertIsNone(c.problems.problem)

    @patch("local_quantities.local.request")
    def test_untrusted_and_partial_responses(self, request):
        for raw in [None, "[]", "{}", "{", '{"kind":"other","kind":"proportional"}']:
            request.return_value = raw
            self.assertIsNone(local.interpret(self.story, parse(self.story)))
        request.side_effect = TimeoutError()
        self.assertIsNone(local.interpret(self.story, parse(self.story)))


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch")
class LinkTests(unittest.TestCase):
    def test_alignment_depends_on_identity_not_magnitude(self):
        from quantity_links import observe
        edit = parse("Change 7 books to 9 books")
        first = parse("7 books and 4 toys")
        features = observe(edit, first)
        self.assertIn(("edit", 0, 1), features[2])
        self.assertNotIn(("edit", 0, 0), features[2])
        self.assertEqual(features, observe(parse("Change 41 books to 58 books"), parse("41 books and 22 toys")))
        self.assertNotEqual(features, observe(edit, parse("4 books and 7 toys")))
