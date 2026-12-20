"""Cross-check the fixed population, intended labels and independent mechanics."""

from collections import Counter, defaultdict
from dataclasses import replace
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
import paired_episodes as p  # noqa: E402
from scale_laws import laws  # noqa: E402


# Literal manifest from the construction plan, separate from the generator.
FACTORS = {
    "train": {"cart": (2, 2), "ball": (2, 3), "sled": (3, 2), "puck": (4, 4)},
    "test": {"wagon": (3, 4), "bead": (4, 3)},
}
BODIES = {"train": ((1, 2), (2, 3)), "test": ((3, 2), (4, 1))}
NAMES = ("mass", "speed")


class EpisodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gold = list(p.episodes())
        cls.energy = next(law for law in laws() if law.output == "kinetic energy")

    def test_exact_population_and_disjoint_sources(self):
        self.assertEqual(len(self.gold), 576)
        self.assertEqual(len({x.episode_id for x in self.gold}), 576)
        self.assertEqual(Counter(x.split for x in self.gold), {"train": 384, "test": 192})
        for split, families in FACTORS.items():
            expected = Counter(product(families, BODIES[split], permutations(NAMES),
                                       permutations(("mass", "speed", "null")), (False, True), (0, 1)))
            actual = Counter((x.family, (x.trajectory[0].mass_kg, x.trajectory[0].speed_m_s),
                              x.order, x.channels, x.mismatch, x.retract) for x in p.episodes(split))
            self.assertEqual(actual, expected)
        for key in (lambda x: x.pair_id, lambda x: x.family, lambda x: x.text,
                    lambda x: x.followup, lambda x: x.trajectory[0], lambda x: x.trace,
                    lambda x: FACTORS[x.split][x.family]):
            self.assertTrue({key(x) for x in p.episodes("train")}.isdisjoint(
                {key(x) for x in p.episodes("test")}))
        with self.assertRaises(ValueError):
            list(p.episodes("validation"))
        with self.assertRaises(ValueError):
            list(p.episodes("train", "unknown"))

    def test_language_equation_and_anonymous_edits_agree(self):
        labels = {"double": 2, "triple": 3, "quadruple": 4}
        for e in self.gold:
            a, b = FACTORS[e.split][e.family]
            # Recover the two assignments from the rendered words alone.
            text = e.text.lower()
            self.assertLess(text.index(e.order[0]), text.index(e.order[1]))
            for name, value in zip(NAMES, (a, b)):
                verb = next(word for word, number in labels.items() if number == value)
                self.assertTrue(f"{verb} the {name}" in text or f"{name} {value} times" in text)
            self.assertIn(e.order[e.retract], e.followup)
            self.assertNotIn(e.order[1 - e.retract], e.followup)
            self.assertEqual(dict(zip(e.order, e.factors)), {"mass": a, "speed": b})
            active = e.order[1 - e.retract]
            expected = (a, 1) if active == "mass" else (1, b)
            self.assertEqual(e.intended, expected)
            self.assertEqual(e.commanded, expected)
            self.assertEqual(e.equation, f"K = m*v^2/2, (m,v) -> ({a}m,{b}v) -> "
                                         f"({expected[0]}m,{expected[1]}v)")
            self.assertEqual(tuple(e.channels[i] for i in e.trace_order), e.order)
            self.assertEqual(e.actions[:2], tuple((0, e.channels.index(k), f)
                                                  for k, f in zip(e.order, e.factors)))
            self.assertEqual(e.actions[2:], ((1, e.trace_order[e.retract], 1),))
            self.assertEqual(e.intended_energy, self.energy.factor(dict(zip(NAMES, expected))))

    def test_literal_doubling_and_asymmetric_withdrawal(self):
        def ratio(mass, speed):
            return self.energy.factor({"mass": mass, "speed": speed})

        self.assertEqual([ratio(2, 1), ratio(1, 2), ratio(2, 2)], [2, 4, 8])
        # A correct number can hide the wrong intervention.
        self.assertEqual(ratio(4, 1), ratio(1, 2))
        for family, values in (("cart", {("mass", 4), ("speed", 2)}),
                               ("sled", {("mass", 4), ("speed", 3)})):
            self.assertEqual({(x.order[x.retract], x.intended_energy) for x in self.gold
                              if x.family == family}, values)

    def test_physics_by_closed_form_and_measured_trace(self):
        # Solve the half-gain recurrence independently for both possible edits.
        self.assertEqual(p.UNITS, {"mass": "kg", "speed": "m/s", "null": "1"})
        for e in self.gold:
            a, b = FACTORS[e.split][e.family]
            start, provisional, revised = e.trajectory
            m, v = start.mass_kg, start.speed_m_s
            if e.mismatch:
                v1 = v * Fraction(b + 1, 2)
                v2 = v * (Fraction(3*b + 1, 4) if e.intended[0] == 1 else Fraction(b + 3, 4))
            else:
                v1, v2 = v*b, v*e.intended[1]
            self.assertEqual((start.t, start.position_m, start.force_n), (0, 0, 0))
            self.assertEqual((provisional.mass_kg, provisional.speed_m_s), (m*a, v1))
            self.assertEqual((revised.mass_kg, revised.speed_m_s), (m*e.intended[0], v2))
            self.assertEqual(tuple(s.t for s in e.trajectory), (0, 1, 2))
            self.assertEqual(e.times, (0, 1, 2))
            for left, right in zip(e.trajectory, e.trajectory[1:]):
                self.assertEqual(right.force_n, right.mass_kg * (right.speed_m_s - left.speed_m_s))
                self.assertEqual(right.position_m - left.position_m,
                                 (right.speed_m_s + left.speed_m_s) / 2)
            for reading, state in zip(e.trace, e.trajectory):
                self.assertEqual(len(reading), 3)
                self.assertEqual(dict(zip(e.channels, reading)),
                                 {"mass": state.mass_kg, "speed": state.speed_m_s, "null": 1})
            observed = dict(zip(e.channels, e.trace[2]))
            actual = Fraction(observed["mass"]) / m, Fraction(observed["speed"]) / v
            self.assertEqual(e.achieved, actual)
            self.assertEqual(e.achieved_energy, self.energy.factor(dict(zip(NAMES, actual))))
            self.assertEqual(e.mismatch, e.intended_energy != e.achieved_energy)

    def test_counterfactual_siblings_and_visibility(self):
        pairs = defaultdict(list)
        for e in self.gold:
            pairs[e.pair_id].append(e)
            self.assertEqual(e.observations(0), (e.trace[0],))
            self.assertEqual(e.observations(2), e.trace)
        self.assertEqual(len(pairs), 288)
        for x, y in pairs.values():
            self.assertEqual({x.retract, y.retract}, {0, 1})
            self.assertEqual(x.text, y.text)
            self.assertEqual(x.trace_order, y.trace_order)
            self.assertEqual(x.actions[:2], y.actions[:2])
            self.assertEqual(x.observations(1), y.observations(1))
            self.assertNotEqual(x.observations(2), y.observations(2))
            self.assertNotEqual(x.intended, y.intended)
            self.assertNotEqual(x.followup, y.followup)
            self.assertEqual(p.falling_channel(x.trace, x.trace_order), x.retract)
            self.assertEqual(p.falling_channel(x.trace, x.trace_order[::-1]), y.retract)
            with self.assertRaises(ValueError):
                p.falling_channel(x.observations(1), x.trace_order)
        for cutoff in (-1, 0.0, True, 3, None):
            with self.assertRaises(ValueError):
                self.gold[0].observations(cutoff)
        for order in ((-1, 0), (2, 3), (1, 1), (True, 0), (0,)):
            with self.assertRaises(ValueError):
                p.falling_channel(self.gold[0].trace, order)
        with self.assertRaises(ValueError):
            p.falling_channel(((0, 1, 2),) * 3, (1, 2))

    def test_counterpairing_preserves_request_and_audit(self):
        for split in FACTORS:
            originals = {e.episode_id: e for e in p.episodes(split)}
            for pairing in ("shuffled", "unrelated"):
                records = list(p.episodes(split, pairing))
                self.assertEqual([r.episode_id for r in records], list(originals))
                donor_counts, views, joint = Counter(), defaultdict(set), Counter()
                blocks = defaultdict(list)
                for row in records:
                    source = originals[row.episode_id]
                    donor = originals[row.trace_id]
                    donor_counts[donor.episode_id] += 1
                    views[row.pair_id].add(row.trace_id)
                    self.assertNotEqual(source.episode_id, donor.episode_id)
                    self.assertEqual(row, replace(source, pairing=pairing, trace=donor.trace,
                                                  trace_id=donor.episode_id))
                    self.assertEqual(row.channels, donor.channels)
                    self.assertEqual(row.trace_order, donor.trace_order)
                    self.assertEqual(row.mismatch, donor.mismatch)
                    self.assertEqual(row.family == donor.family, pairing == "shuffled")
                    joint[row.family, row.retract, donor.retract] += 1
                    blocks[row.family, row.order, row.channels, row.mismatch].append(
                        row.retract == donor.retract)
                self.assertTrue(all(len(v) == 4 and sum(v) == 2 for v in blocks.values()))
                self.assertEqual(set(donor_counts.values()), {1} if pairing == "shuffled" else {2})
                if pairing == "shuffled":
                    self.assertEqual(joint, {k: 24 for k in product(FACTORS[split], (0, 1), (0, 1))})
                else:
                    # Each unrelated donor serves opposite labels. Donor frequencies can vary.
                    self.assertTrue(all(len(v) == 1 for v in views.values()))
                    for family, donor_label in product(FACTORS[split], (0, 1)):
                        self.assertEqual(joint[family, 0, donor_label], joint[family, 1, donor_label])

    def test_report_and_controls(self):
        result = p.report()
        self.assertEqual(result, json.loads((HERE / "results/paired_episodes.json").read_bytes()))
        for split, n in (("train", 384), ("test", 192)):
            summary = result["splits"][split]
            for name in ("first_mention_correct", "speed_mismatches",
                         "cutoff_1_ceiling", "uncalibrated_ceiling"):
                self.assertEqual(summary[name], n // 2)
            self.assertEqual(summary["swapped_correct"], 0)
            self.assertEqual(summary["views"]["gold"]["falling_channel_correct"], n)
            for name in ("shuffled", "unrelated"):
                self.assertEqual(summary["views"][name]["falling_channel_correct"], n // 2)


if __name__ == "__main__":
    unittest.main()
