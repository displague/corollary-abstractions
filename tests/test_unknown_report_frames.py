"""Check the diagnostic without using any trained reader or held-out text."""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional reader diagnostics")
class FrameTests(unittest.TestCase):
    def setUp(self):
        import unknown_report_frames as frames
        self.frames = frames
        self.cases = {"toy": [{"word": "jubes"}, {"word": "quolds"}]}
        self.groups = frames.group(self.cases, {"might": 3, "can": 4})

    def test_aliases_preserve_frames_and_include_suffix(self):
        self.assertEqual(len(self.groups), 4)
        self.assertEqual([g["words"] for g in self.groups], [["jubes", "quolds"]]*4)
        self.cases["toy"].append({"word": "quold"})
        self.assertEqual(len(self.frames.group(self.cases, {"might": 3, "can": 4})), 8)
        with self.assertRaisesRegex(ValueError, "Expected a new verb"):
            self.frames.group(self.cases, {"jubes": 3})

    def test_correct_roles_do_not_imply_correct_attitude(self):
        frames = self.frames
        targets = {t: pair[0] for w in ("says", "thinks", "jubes") for t, pair in frames.frames(w)}

        class Neutral:
            def classify(self, turn):
                return targets[turn]

        counts = frames.evaluate(Neutral(), self.groups)["counts"]
        self.assertEqual(counts["roles"], 4)
        self.assertEqual(counts["opaque_exact"], 4)
        self.assertEqual(counts["known_pairs"], 0)
        self.assertEqual(counts["known_exact"], 4)
        expected = self.groups[0]["targets"][0]
        self.assertFalse(frames.roles(replace(expected, speaker=expected.owner), expected))
        for value in (None, "other"):
            self.assertFalse(frames.name_present(value))
            self.assertFalse(frames.roles(value, expected))
