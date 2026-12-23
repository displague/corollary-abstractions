"""Representation comparisons without scoring or invoking a reader."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import lesson_representation as study


def fixture():
    canonical = []
    for i in range(32):
        # Vary the suffix across question groups but never between its conditions.
        suffix = [f"At booth{'x'*(i+1)}, use 3 tickets for 5 points.",
                  "The copper case has 6 tickets; the indigo case has 12 tickets.",
                  "Kavren gets vurdik; Gevlin gets fenlar." if i % 2 == 0 else
                  "Kavren gets copper; Gevlin gets indigo.",
                  "How many points does Kavren get?", "Why?"]
        lessons = [None, "Drevik means playful. Tovlen means serious.",
                   "Vurdik means copper. Fenlar means indigo.",
                   "Fenlar means indigo. Vurdik means copper.",
                   "Vurdik means indigo. Fenlar means copper.",
                   "Fenlar means copper. Vurdik means indigo."]
        canonical.extend([suffix if lesson is None else [lesson, *suffix] for lesson in lessons])
    return [canonical[i] for i in sorted(range(192), key=lambda i: sha256(f"lesson-0166/{i}".encode()).digest())]


class RepresentationTests(unittest.TestCase):
    def test_anonymous_identity_crosses_turns_and_case(self):
        self.assertEqual(study.anonymous(["Zig and Zag", "zag and zig"]), ((0, 1, 2), (2, 1, 0)))
        self.assertNotEqual(study.anonymous(["Zig means red", "zig red"]),
                            study.anonymous(["Zig means blue", "zig red"]))

    def test_pairs_and_actual_encoder_under_a_small_inventory(self):
        histories = fixture()
        vocab = {"<word>": 2, "<num>": 3, "means": 4, "<name0>": 5, "<name1>": 6}
        with (patch.object(study.dr, "common", return_value={"at", "the", "how", "why"}),
              patch.object(study.dr, "english", return_value={"means", "for"}),
              patch.object(study, "frozen_vocabularies", return_value=({"synthetic": vocab}, {}))):
            result = study.measure(histories)
            self.assertEqual(result, study.measure(histories))
        self.assertEqual(result["opposite_pairs"], 64)
        json.dumps(result, allow_nan=False)
        for arm in ("alias", "direct"):
            counts = result["pair_counts"][arm]
            self.assertEqual(counts["word_bags"]["history"], {"equal": 32})
            self.assertEqual(counts["without_lesson"]["history"], {"equal": 32})
            for view in ("surface", "anonymous_repeated_identity"):
                self.assertEqual(counts[view]["history"], {"different": 32})
            self.assertEqual(counts["empty/scan_tokens"]["history"], {"equal": 32})
            self.assertEqual(counts["empty/synthetic"]["history"], {"equal": 32})
            assignment = result["turn_counts"][arm]["empty"]["assignment"]
            self.assertEqual(assignment["assignment_features_unavailable"], 96)
            self.assertEqual(assignment["assignment_not_two_literals"], 96)
            self.assertGreater(result["turn_counts"][arm]["rate_words"]["amounts"]["bound_unit_tokens"], 0)

    def test_rejects_schedule_damage_even_if_length_is_preserved(self):
        histories = fixture()
        histories[0] = histories[1]
        with self.assertRaisesRegex(ValueError, "distinct"):
            study.validate(histories)
        histories = fixture()
        row = study.schedule()[4]
        histories[row] = [*histories[row]]
        histories[row][0] = "A different lesson."
        with self.assertRaisesRegex(ValueError, "word bag"):
            study.validate(histories)

    def test_rejected_scan_is_not_a_collision(self):
        self.assertEqual(study.relation((None,), (None,)), "unavailable")
        self.assertEqual(study.relation(((1,),), ((1,),)), "equal")

    def test_missing_lexical_input_preserves_surface_controls(self):
        with patch.object(study.dr, "common", side_effect=FileNotFoundError):
            result = study.measure(fixture())
        self.assertEqual(result["lexical_input"]["status"], "unavailable")
        for arm in ("alias", "direct"):
            counts = result["pair_counts"][arm]
            self.assertEqual(counts["surface"]["history"], {"different": 32})
            self.assertEqual(counts["empty/scan_tokens"]["history"], {"unavailable": 32})
            self.assertEqual(counts["rate_words/expanded-47"]["history"], {"unavailable": 32})


if __name__ == "__main__":
    unittest.main()
