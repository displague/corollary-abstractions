"""Scaling-reader regressions. No downloads, model calls or training at import."""

from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("scaling reader requires PyTorch")

import torch  # noqa: E402
import scale_challenge  # noqa: E402
import scale_chat as chat  # noqa: E402
import scale_reader as sr  # noqa: E402
import train_scale as train  # noqa: E402


class ScalingSessionTests(unittest.TestCase):
    def setUp(self):
        self.session = chat.Session(None)
        self.laws = self.session.library

    def test_masking_erases_identity_and_magnitude(self):
        first = sr.tokenize("If mass doubles, what happens to density?", self.session.lexicon)
        second = sr.tokenize("If time halves, what happens to speed?", self.session.lexicon)
        self.assertEqual(first.tokens, second.tokens)
        self.assertNotEqual(first.names, second.names)
        self.assertNotEqual(first.factors, second.factors)

    def test_both_expands_before_scoring(self):
        for text in ["double both mass and volume", "both mass and volume are doubled",
                     "mass and volume both double"]:
            turn = sr.tokenize(text, self.session.lexicon)
            self.assertEqual(list(turn.factors.values()), [2, 2])
            self.assertEqual(list(turn.names.values()), ["mass", "volume"])
        for text in ["double both mass and volume both", "double both mass",
                     "both mass and volume", "mass and volume both double and triple"]:
            with self.subTest(text=text), self.assertRaises(sr.Clarify):
                sr.tokenize(text, self.session.lexicon)

    def test_unusable_changes_and_conflicting_intermediate(self):
        for changes in [{"mass": 2, "time": 3}, {"length": 2}, {"density": 2}]:
            with self.assertRaises(sr.Clarify):
                chat.calculate(sr.Reading("density", changes), self.laws)
        with self.assertRaises(sr.Clarify):
            chat.calculate(sr.Reading("kinetic energy", {"speed": 2, "time": 3}), self.laws)

    def test_chains_and_exact_cancellation(self):
        for output, changes, factors in [
            ("kinetic energy", {"time": 3, "distance": 2}, [Fraction(2, 3), Fraction(4, 9)]),
            ("kinetic energy", {"time": 2, "distance": 2}, [1, 1]),
            ("absorbance", {"volume": 3, "path length": 2}, [Fraction(1, 3), Fraction(2, 3)]),
        ]:
            steps = chat.calculate(sr.Reading(output, changes), self.laws)
            self.assertEqual([s.factor for s in steps], factors)
            self.assertIn(steps[0].law.statement_id, chat.explain(steps))
            if output == "kinetic energy":
                self.assertIn("uniform speed", chat.describe(steps))

    def test_transfer_rechecks_both_roles_and_target_equation(self):
        for changes in ({"volume": 3}, {"mass": 3}, {"mass": 2, "volume": 3}):
            step, = chat.calculate(sr.Reading("density", changes), self.laws)
            for name in ("molarity", "speed"):
                target, _ = chat.transfer(step, self.laws[name])
                self.assertEqual(target.factor, step.factor)
        step, = chat.calculate(sr.Reading("force", {"mass": 2}), self.laws)
        self.assertEqual(chat.transfer(step, self.laws["voltage"])[0].changes, {"resistance": 2})
        step, = chat.calculate(sr.Reading("circle area", {"radius": 2}), self.laws)
        with self.assertRaises(sr.Clarify):
            chat.transfer(step, self.laws["sphere volume"])
        gravity, = chat.calculate(sr.Reading("gravitational force", {"first mass": 2}), self.laws)
        with self.assertRaises(sr.Clarify):
            chat.transfer(gravity, self.laws["electric force"])

    def test_fresh_names_are_session_scoped(self):
        s = self.session
        s.reply("call the radius reach")
        self.assertEqual(s.lexicon["reach"], "radius")
        s.reply("call mass reach")
        s.reply("call mass double")
        self.assertEqual(s.lexicon["reach"], "radius")
        self.assertNotIn("double", s.lexicon)
        s.reply("reset")
        self.assertNotIn("reach", s.lexicon)

    def test_confirmation_is_one_turn_and_never_an_implicit_premise(self):
        s = self.session
        reading = sr.Reading("density", {"mass": Fraction(3)})
        with patch.object(s, "read", return_value=(reading, True)):
            for interruption in ["no", "help", "why", "reset"]:
                self.assertIn("yes/no", s.reply("ambiguous"))
                self.assertEqual(s.steps, [])
                s.reply(interruption)
                self.assertIsNone(s.pending)
                self.assertIn("no pending", s.reply("yes"))
            s.reply("ambiguous")
            self.assertIn("density triples", s.reply("yes"))
            self.assertIn("mass_density", s.reply("why"))

    def test_negative_controls(self):
        s = self.session
        for text in ["Either mass doubles or volume halves", "what is density",
                     "unknown mass times 8", "what happens to speed if time changes by 15%"]:
            with self.subTest(text=text), self.assertRaises(sr.Clarify):
                s.read(text, train.grammar_control)

    def test_all_generated_bindings_and_control_ceiling(self):
        rows = train.training_data()
        self.assertEqual(len(rows), 21654)
        for _, y, p in rows:
            self.assertEqual(sorted(i-1 for i in p if i > 0),
                             [j for j, role in enumerate(y) if role == sr.BOUND])
        for seed, split in enumerate(["mixed", "three"]):
            for x, y, p in train.dataset(split, 5000, seed):
                self.assertEqual(train.grammar_control(x), (y, p))

    @unittest.skipUnless(chat.CHECKPOINT.exists(), "train or run the demo first")
    def test_local_model_conversation(self):
        s = chat.Session(chat.load_model(chat.CHECKPOINT))
        self.assertIn("2/3", s.reply("If mass doubles and volume triples, what happens to density?"))
        self.assertIn("2/3", s.reply("Does that transfer to speed?"))
        self.assertIn("average_speed", s.reply("why?"))
        self.assertIn("speed doubles", s.reply("What if I halve the time instead?"))
        self.assertIn("4/9", s.reply("What happens to kinetic energy if I double distance and triple time?"))
        self.assertIn("yes/no", s.reply("Could you please estimate the density if I triple the mass?"))
        self.assertIn("density triples", s.reply("yes"))
        s.reply("Call the radius reach")
        self.assertIn("9 times", s.reply("If I triple reach, what happens to the area of a circle?"))
        self.assertIn("different typed formulas", s.reply("What about sphere volume?"))

    def test_authored_sets_have_independently_scorable_answers(self):
        samples = scale_challenge.QUESTIONS
        expected = json.loads((HERE / "results/scale_dialogue.json").read_bytes())["11"]["questions"]
        self.assertEqual(set(samples), {"development", "fresh", "dialogue"})
        self.assertEqual(set(samples.values()), set((HERE / "scale_samples").glob("*.json")))
        for split, path in samples.items():
            raw = path.read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(sha256(raw).hexdigest(), expected[split]["sha256_lf"], split)
            rows = json.loads(raw)
            self.assertEqual(len(rows), 24)
            self.assertEqual(len({row["question"] for row in rows}), 24)
            self.assertEqual(sum(bool(row["changes"]) for row in rows), 20)
            for row in rows:
                self.assertTrue(row["changes"].keys() <= set(self.laws[row["output"]].inputs))

    def test_size_and_safe_load(self):
        model = sr.Reader()
        self.assertEqual(sum(p.numel() for p in model.parameters()), 14405)
        with patch.object(torch, "load", return_value=model.state_dict()) as load:
            chat.load_model("local.pt")
            load.assert_called_once_with("local.pt", map_location="cpu", weights_only=True)
