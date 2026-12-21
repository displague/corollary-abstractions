"""Reference routing, provenance and analogy controls for local chat."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import chat_library as library  # noqa: E402


class ReferenceTests(unittest.TestCase):
    def test_every_scaling_output_reaches_its_own_formula(self):
        laws = library.scale_laws.laws()
        self.assertEqual(len(laws), 20)
        for law in laws:
            with self.subTest(output=law.output):
                answer = library.reply(f"What's the formula for {law.output}?")
                self.assertIn(law.formula, answer)
                self.assertIn(law.statement_id, answer)
                self.assertIn(law.conditions[0], answer)
                self.assertEqual(answer, library.reply(law.statement_id))

    def test_authored_titles_round_trip_without_reading_bulk_or_holdout(self):
        original = Path.read_text
        files = []

        def read(path, **kwargs):
            self.assertEqual(path.parent.parent, ROOT / "data")
            self.assertNotIn(path.parent.name, {"lean_workbook", "ingested_arithmetic"})
            files.append(path)
            return original(path, **kwargs)

        library._library.cache_clear()
        with patch.object(Path, "read_text", read):
            answer = library.reply("Can you explain Hooke’s law, please?")
            self.assertIn("F = -k*x", answer)
            self.assertIn("elastic limit", answer)
            self.assertIn("empirical", answer)
        for path in set(files):
            for node in json.loads(path.read_text(encoding="utf-8"))["statement_nodes"]:
                with self.subTest(title=node["title"]):
                    answer = library.reply(f"What is {node['title']}?")
                    self.assertIn(node["semantic_interpretation"]["statement_meaning"], answer)
                    self.assertIn(node["statement_id"], answer)

    def test_ordinary_reference_phrasings(self):
        for query, term in (
            ("What does mass density mean?", "Density is mass per unit volume."),
            ("How do I calculate the area of a circle?", "A = pi*r^2"),
            ("Define KINETIC   ENERGY.", "KE = (1/2)*m*v^2"),
            ("Show me the equation for average speed", "v = d/t"),
            ("Explain the Pythagorean theorem.", "a^2 + b^2 = c^2"),
        ):
            with self.subTest(query=query):
                self.assertIn(term, library.reply(query))

    def test_roles_and_repeated_powers(self):
        answer = library.reply("How are speed and density related?")
        self.assertIn("ratios", answer)
        self.assertIn("distance to mass", answer)
        self.assertIn("time to volume", answer)
        self.assertIn("which factors to pair", library.reply("Compare rectangle area and force"))
        self.assertIn("More than one pairing", library.reply(
            "What do gravitational force and electric force have in common?"))
        self.assertIn("constants", library.reply("Compare circle area to square area"))

    def test_different_degrees_and_fixed_factors(self):
        self.assertIn("differently", library.reply("Are speed and force similar?"))
        # Circumference and force share a typed skeleton. Only one has two
        # variable inputs. A skeleton-only baseline would report a match.
        self.assertIn("differently", library.reply("Compare circumference with force"))
        answer = library.reply("Which other formulas are structurally similar to speed?")
        self.assertIn("density", answer)
        self.assertIn("molarity", answer)
        self.assertNotIn("force", answer)
        self.assertIn("no other", library.reply("What else scales like kinetic energy?"))

    def test_reference_does_not_steal_calculations_or_followups(self):
        dialogue = (
            "I'm a distance runner that can run 20 miles per day.",
            "I've been running for 3 days, how far have I travelled?",
            "I ran twice as far and took 50% more time. How did my average speed change?",
            "Would that also work for density?",
            "what about my distance?",
        )
        outputs = [law.output for law in library.scale_laws.laws()]
        self.assertEqual(sum(any(name in turn for name in outputs) for turn in dialogue), 2)
        for query in dialogue + (
            "density", "What is my speed?", "What is density if mass doubles?",
            "Explain why speed changed.", "What does my speed mean?", "What is wrong?",
            "Compare force to my distance", "physics.mechanics.unknown",
        ):
            with self.subTest(query=query):
                self.assertIsNone(library.reply(query))


if __name__ == "__main__":
    unittest.main()
