"""Construction refusals and conditional witness checks for ADR 0166."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import lesson_evidence as evidence


class LessonEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.histories, cls.keys = evidence.load()

    def find(self, condition, direct=False, person=0):
        for history, key in zip(self.histories, self.keys, strict=True):
            if (key["writer"], key["index"], key["person"], key["direct"], key["condition"]) == (
                    "a", 0, person, direct, condition):
                return history, key, evidence.reference_witness(key)
        self.fail("registered member missing")

    def test_full_population_and_both_assignment_directions(self):
        self.assertEqual(len(self.histories), 192)
        self.assertEqual(sum(len(history) for history in self.histories), 1120)
        self.assertEqual(sum(key["answer"] is None for key in self.keys), 32)
        for history, key in zip(self.histories, self.keys, strict=True):
            witness = evidence.reference_witness(key)
            self.assertTrue(evidence.verify_witness(history, key, witness))
            if key["status"] == "supported":
                target, other = key["assignments"][key["person"]], key["assignments"][1-key["person"]]
                self.assertEqual((target["person"], other["person"]), (key["target"], key["other"]))
                self.assertEqual((target["answer"], other["answer"]), (key["answer"], key["other_answer"]))
                self.assertEqual(target["answer"] * key["divisor"] // key["output"], key["amount"])
                self.assertEqual(other["answer"] * key["divisor"] // key["output"], key["other_amount"])
                self.assertNotEqual(target["amount"], other["amount"])
                self.assertEqual(target["lesson"] is None, key["direct"])
                self.assertEqual(other["lesson"] is None, key["direct"])
            else:
                self.assertEqual(witness["assignments"], [])
                self.assertEqual(len(witness["missing"]), 2)
        for history, key in zip(reversed(self.histories), reversed(self.keys), strict=True):
            self.assertTrue(evidence.verify_witness(history, key, evidence.reference_witness(key)))

    def test_mapping_orders_change_only_taught_assignments(self):
        groups = {}
        for key in self.keys:
            group = (key["writer"], key["index"], key["person"], key["direct"])
            groups.setdefault(group, {})[key["condition"]] = key
        self.assertEqual(len(groups), 32)
        for group, cases in groups.items():
            results = [cases[condition]["answer"] for condition in range(6)]
            rows = [cases[condition]["other_answer"] for condition in range(6)]
            if group[3]:
                self.assertEqual(len(set(results)), 1)
                self.assertEqual(len(set(rows)), 1)
            else:
                self.assertEqual(results, [None, None, results[2], results[2], rows[2], rows[2]])
                self.assertEqual(rows, [None, None, rows[2], rows[2], results[2], results[2]])
                self.assertNotEqual(results[2], results[4])

    def test_deleted_and_duplicated_member(self):
        with self.assertRaisesRegex(evidence.EvidenceError, "missing or extra"):
            evidence.check_population(self.histories[:-1], self.histories)
        # Choose identical-length histories for a targeted duplicate failure.
        duplicate = self.histories.copy()
        i = next(i for i in range(1, len(duplicate)) if len(duplicate[i]) == len(duplicate[0]))
        duplicate[i] = duplicate[0]
        with self.assertRaisesRegex(evidence.EvidenceError, "duplicated history"):
            evidence.check_population(duplicate, self.histories)

    def test_changed_question_and_wrong_schedule_refused(self):
        altered = deepcopy(self.histories)
        altered[0][-2] += " now"
        with self.assertRaisesRegex(evidence.EvidenceError, "differs"):
            evidence.check_population(altered, self.histories)
        with self.assertRaisesRegex(evidence.EvidenceError, "differs"):
            evidence.check_population(self.histories[::-1], self.histories)

    def test_swapped_lesson_key(self):
        history, key, witness = self.find(2)
        _, swapped, swapped_witness = self.find(4)
        with self.assertRaisesRegex(evidence.EvidenceError, "stale episode"):
            evidence.verify_witness(history, swapped, witness)
        with self.assertRaisesRegex(evidence.EvidenceError, "stale episode"):
            evidence.verify_witness(history, key, swapped_witness)
        # The same set of literal words can point at the wrong teaching mark.
        wrong = deepcopy(witness)
        wrong["assignments"][0]["lesson"]["mark"] = wrong["assignments"][1]["lesson"]["mark"]
        with self.assertRaisesRegex(evidence.EvidenceError, "disagrees"):
            evidence.verify_witness(history, key, wrong)

    def test_wrong_source_span(self):
        history, key, witness = self.find(2)
        witness["assignments"][0]["marked_amount"]["amount"]["start"] -= 1
        with self.assertRaisesRegex(evidence.EvidenceError, "wrong source span"):
            evidence.verify_witness(history, key, witness)

    def test_right_number_for_wrong_owner(self):
        history, key, witness = self.find(2)
        witness["target"], witness["other"] = witness["other"], witness["target"]
        with self.assertRaisesRegex(evidence.EvidenceError, "disagrees"):
            evidence.verify_witness(history, key, witness)
        witness = evidence.reference_witness(key)
        first = witness["assignments"][0]
        second = witness["assignments"][1]
        first["person"], second["person"] = second["person"], first["person"]
        with self.assertRaises(evidence.EvidenceError):
            evidence.verify_witness(history, key, witness)

    def test_stale_definition_after_reset_or_revision(self):
        history, key, witness = self.find(3)
        _, _, old = self.find(2)
        witness["assignments"][0]["lesson"] = old["assignments"][0]["lesson"]
        with self.assertRaisesRegex(evidence.EvidenceError, "stale source"):
            evidence.verify_witness(history, key, witness)
        witness = evidence.reference_witness(key)
        witness["assignments"][0]["lesson"]["mark"]["revision"] = 1
        with self.assertRaisesRegex(evidence.EvidenceError, "stale source"):
            evidence.verify_witness(history, key, witness)

    def test_invented_link_on_absent_or_irrelevant_lesson(self):
        for condition in (0, 1):
            history, key, witness = self.find(condition)
            self.assertEqual(witness["assignments"], [])
            witness["assignments"].append({"person": witness["target"], "amount": 6})
            with self.assertRaisesRegex(evidence.EvidenceError, "invented"):
                evidence.verify_witness(history, key, witness)

    def test_changed_unit_even_when_the_equation_balances(self):
        history, key, witness = self.find(2)
        witness["unit"] = witness["source"]
        for row in witness["assignments"]:
            self.assertEqual(row["amount"] * witness["output"], row["answer"] * witness["divisor"])
        with self.assertRaisesRegex(evidence.EvidenceError, "disagrees"):
            evidence.verify_witness(history, key, witness)

    def test_rate_and_inverse_required_for_other_owner_as_well(self):
        history, key, witness = self.find(2)
        witness["assignments"][1]["answer"] += 1
        with self.assertRaisesRegex(evidence.EvidenceError, "inverse"):
            evidence.verify_witness(history, key, witness)

    def test_direct_assignment_has_no_lesson_dependency(self):
        history, key, witness = self.find(2, direct=True)
        witness["assignments"][0]["lesson"] = key["lessons"][0]
        with self.assertRaisesRegex(evidence.EvidenceError, "disagrees"):
            evidence.verify_witness(history, key, witness)

    def test_exact_source_file_seal(self):
        read_bytes = Path.read_bytes

        def corrupted(path):
            data = read_bytes(path)
            return data.replace(b"copper", b"bronze", 1) if path.name == "worlds_a.json" else data

        with patch.object(Path, "read_bytes", corrupted):
            with self.assertRaisesRegex(evidence.EvidenceError, "source seal failed: worlds_a"):
                evidence.load()

    def test_reading_disagreement_after_seal_passes(self):
        # A synthetic corrupted seal exercises the between-source check. The
        # real independent readers must still be verified separately below.
        rows = [[key[field] for field in evidence.LABEL_FIELDS] for key in self.keys]
        i = next(i for i, row in enumerate(rows) if row[2] is not None)
        rows[i][2], rows[i][3] = rows[i][3], rows[i][2]
        payload = "".join(evidence.canonical(row) + "\n" for row in rows).encode("ascii")
        read_bytes = Path.read_bytes

        def supplied(path):
            return payload if path.name == "readings.jsonl" else read_bytes(path)

        with patch.object(Path, "read_bytes", supplied), patch.object(
                evidence, "READING_SEAL", evidence.sha256(payload).hexdigest()):
            with self.assertRaisesRegex(evidence.EvidenceError, "independent reading disagreement"):
                evidence.check_readings(self.histories, self.keys)

    @unittest.skipUnless((evidence.ROOT / "readings.jsonl").exists(), "independent reading seal remains closed")
    def test_actual_readings_after_capture(self):
        self.assertEqual(evidence.check_readings(self.histories, self.keys), 192)


if __name__ == "__main__":
    unittest.main()
