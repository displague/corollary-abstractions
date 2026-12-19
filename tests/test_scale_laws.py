"""Checks for the predictions in experiments/scale_laws.py."""

import json
import sys
import unittest
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import scale_laws as scale  # noqa: E402


def gravity_node():
    corpus = json.loads((ROOT / "data/physics/nodes.json").read_text(encoding="utf-8"))
    return next(node for node in corpus["statement_nodes"]
                if node["statement_id"] == "physics.gravitation.newton_universal_gravitation")


class ScalingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.laws = {law.output: law for law in scale.laws()}

    def test_named_outputs_have_distinct_sources_and_scopes(self):
        self.assertEqual(len(self.laws), 20)
        self.assertEqual(len(scale.laws()), len(self.laws))
        ids = {law.statement_id for law in self.laws.values()}
        self.assertEqual(len(ids), len(self.laws))
        self.assertEqual({sid.split(".")[0] for sid in ids},
                         {"physics", "chemistry", "geometry", "diffgeo"})
        names = set(self.laws)
        for law in self.laws.values():
            self.assertTrue(law.conditions)
            self.assertIn("=", law.formula)
            self.assertEqual(law.inputs, tuple(law.powers))
            names.update(law.inputs)
        self.assertLessEqual(set(scale.ALIASES.values()), names)
        self.assertIn("Nonzero elapsed time", self.laws["speed"].conditions)
        self.assertEqual(self.laws["voltage"].formula, "V = I*R")

    def test_ratio_twins(self):
        ratios = [self.laws[key] for key in ("speed", "density", "molarity")]
        self.assertEqual(len({law.typed for law in ratios}), 1)
        for law in ratios:
            numerator, denominator = law.inputs
            self.assertEqual(law.factor({numerator: 2, denominator: 3}), Fraction(2, 3))
            self.assertEqual(law.factor({denominator: Fraction(2, 5)}), Fraction(5, 2))

    def test_radius_alone_does_not_determine_the_answer(self):
        expected = {"circle curvature": Fraction(1, 2), "circumference": 2,
                    "circle area": 4, "sphere surface area": 4, "sphere volume": 8}
        actual = {name: self.laws[name].factor({"radius": 2}) for name in expected}
        self.assertEqual(actual, expected)
        self.assertEqual(sum(v == 2 for v in actual.values()), 1)  # echo baseline

    def test_other_dimensions_and_products(self):
        for output in ("rectangle area", "triangle area", "force", "voltage"):
            law = self.laws[output]
            first, second = law.inputs
            self.assertEqual(law.factor({first: 2, second: 3}), 6)
        for name in ("square area", "cube surface area"):
            self.assertEqual(self.laws[name].factor({"side": 3}), 9)
        self.assertEqual(self.laws["cube volume"].factor({"side": 3}), 27)
        self.assertEqual(self.laws["prism volume"].factor({"height": 2, "width": 3}), 6)

    def test_chaining_preserves_fractions(self):
        # At constant speed the trip average is the speed in the kinetic energy.
        speed = self.laws["speed"].factor({"distance": 2, "time": 3})
        energy = self.laws["kinetic energy"].factor({"speed": speed, "mass": 3})
        self.assertIsInstance(energy, Fraction)
        self.assertEqual(energy, Fraction(4, 3))
        molarity = self.laws["molarity"].factor({"moles": 3, "volume": 4})
        absorbance = self.laws["absorbance"].factor({"molarity": molarity, "path length": 2})
        self.assertEqual(absorbance, Fraction(3, 2))

    def test_inverse_square_and_change_of_exponent(self):
        gravity = self.laws["gravitational force"]
        electric = self.laws["electric force"]
        self.assertEqual(gravity.typed, electric.typed)
        for law in (gravity, electric):
            self.assertEqual(law.factor({"distance": 2}), Fraction(1, 4))
            self.assertEqual(law.factor({law.inputs[0]: 2, "distance": 3}), Fraction(2, 9))
        copy = gravity_node()
        signature = copy["structural_signature"]
        signature["anonymized_template"] = signature["anonymized_template"].replace("^2", "^3")
        modified = scale._compile(copy)
        self.assertNotEqual(modified.typed, gravity.typed)
        self.assertEqual(modified.factor({"distance": 2}), Fraction(1, 8))

    def test_invalid_changes(self):
        law = self.laws["speed"]
        for bad in ({}, {"distance": 1, "mass": 2}, {"time": 0}, {"time": -1},
                    {"distance": True}, {"time": 0.1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                law.factor(bad)

    def test_no_guess_for_unsupported_templates(self):
        for term in ("SOURCE1 + SOURCE2", "SOURCE1 ^ SOURCE2", "EXP(SOURCE1 * SOURCE2)",
                     "sum_total(SOURCE1 * SOURCE2)", "SOURCE1 * COUPLING * SOURCE2",
                     "SOURCE1 * SOURCE2 * OTHER"):
            with self.subTest(term=term), self.assertRaises(ValueError):
                copy = gravity_node()
                copy["structural_signature"]["anonymized_template"] = (
                    f"COUPLING = CONSTANT * ({term}) / SEPARATION^2"
                )
                scale._compile(copy)
