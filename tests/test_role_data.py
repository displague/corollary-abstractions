"""Offline synthetic checks of the ROLE-LINKS split and family exclusions."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments import role_data as data


class RoleData(unittest.TestCase):
    def test_threshold_includes_equality_and_short_spans(self):
        # These sets of three trigrams share two, so the union has four.
        train = [(tuple("abcde"),), (tuple("abcxe"),), (tuple("ab"),)]
        held = [(tuple("abcdf"),), (tuple("ab"),)]
        self.assertEqual(data.overlaps(train, held), ({2}, {0}))
        self.assertEqual(data.overlaps(train, []), (set(), set()))

    def test_actual_and_inferred_boundary_with_masked_values(self):
        held = data.project("A scored 13 and B scored 7. Compare them. What is the lead?",
                            "A scored 13 and B scored 7.")
        self.assertEqual(len(held), 3)
        train = [data.project("A scored 8 and B scored 4. Who won?"),
                 data.project("A scored 5 and B scored 3. Compare them. What is their sum?"),
                 data.project("A scored 2 and B scored 9.")]
        self.assertEqual(data.overlaps(train, [held]), ({0, 1, 2}, set()))
        with self.assertRaises(ValueError):
            data.project("A scored 5 and B scored 3. Who won?", "C has 7.")

    def test_pin_before_projection_and_no_answer_dependency(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"synthetic.json"
            text = json.dumps([dict(body="M has 12 apples. N has 4 apples.",
                                    a="How many in all?", b="What about L?")], indent=2)
            path.write_bytes(text.replace("\n", "\r\n").encode())
            pin = sha256(text.encode()).hexdigest()
            held = data._held(path, pin, 1, "body", ("a", "b"))
            self.assertEqual(len(held), 2)
            self.assertNotIn("12", json.dumps(held))
            with self.assertRaises(ValueError):
                data._held(path, pin, 2, "body", ("a",))
            path.write_bytes((text+" ").encode())
            with self.assertRaises(ValueError):
                data._held(path, pin, 1, "body", ("a",))

    def test_single_match_excludes_every_sibling_across_sources(self):
        long_query = "Which amount would remain if the bigger quantity were reduced by the smaller quantity?"
        held = [data.project("Found 9 and 2. "+long_query)]
        a = [("Have 6 or 3. "+long_query, (1, 0, 1)),
             ("Have 6 or 3. What is the product?", (2, 0, 1)),
             ("Have 6 or 3. What is the sum?", (0, 0, 1))]
        b = [("Have 9 or 2. How many in all?", (0, 0, 1)),
             ("Have 9 or 2. What is the ratio?", (3, 0, 1)),
             ("Have 9 or 2. Subtract in reverse order.", (1, 1, 0)),
             ("Have 9 or 2. How many are unopened?", None)]
        safe = [("We ran 5 miles in 2 hours. How far did others run?", None)]
        sources = dict(first=(a, 3), second=(b, 4), third=(safe, 1))
        kept, audit = data.filter_rows(sources, {"held": held})
        self.assertEqual(kept, safe)
        self.assertEqual(audit["direct"], 1)
        self.assertEqual(audit["removed"], 7)
        self.assertEqual(audit["blocked_families"], 1)
        self.assertEqual(audit["sources"]["second"]["removed"], 4)
        self.assertEqual(audit["exclusions"]["held"]["near_only"], 1)
        self.assertEqual(audit["train_sha256"], sha256(json.dumps(kept).encode()).hexdigest())
        self.assertNotIn("unopened", json.dumps(audit))

    def test_conflicting_or_split_scene_is_rejected(self):
        example = ("I have 3 sacks of 8 tokens. How many?", (2, 0, 1))
        missing = ("I have 4 sacks of 7 tokens. How many?", None)
        unrelated = ("I put 4 apples into 2 bags. How many bags?", None)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            data.filter_rows({"train": ([example, missing], 1)}, {})
        with self.assertRaisesRegex(ValueError, "Partial"):
            data.filter_rows({"train": ([example], 3)}, {})
        with self.assertRaisesRegex(ValueError, "boundaries"):
            data.filter_rows({"train": ([example, unrelated], 2)}, {})


if __name__ == "__main__":
    unittest.main()
