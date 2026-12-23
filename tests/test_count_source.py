"""No online resources, native library or fitted inventory models required."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/"experiments"


class Vocabulary:
    """An intentionally incomplete noun graph."""
    def known(self, word):
        return word in {"apple", "apples", "cones", "fruit", "shapes", "pine cones", "stand"}

    def path(self, item, category):
        return (item, category) if (item, category) in {
            ("apple", "fruit"), ("apples", "fruit"), ("cones", "shapes"), ("pine cones", "shapes")} else ()

    def lemma(self, synset):
        return synset


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import count_source_score as score
            from dialogue import Answer
        cls.answer = Answer
        cls.score = score
        cls.reader = score.source
        cls.policy = score.source.Policy("symbolic", (), Vocabulary())

    def test_missing_item_and_disagreement_block_the_total(self):
        ok = self.reader.resolve("2 apples, 3 pine cones. Fruit?", self.policy)
        self.assertEqual(ok.total, 2)
        self.assertEqual(ok.parts[1][1], "pine cones")
        for text in ("2 apples, 3 zyzzyxes. Fruit?", "2 apples, 3 cones. Fruit or shapes?",
                     "2.5 apples, 3 cones. Fruit?", "-2 apples, 3 cones. Fruit?",
                     "2 apples, 3 cones. What else?"):
            self.assertIsNone(self.reader.resolve(text, self.policy), text)

    def test_counted_articles_require_two_votes_and_digits_cannot_be_dropped(self):
        models = tuple(type("Voter", (), {"seed": seed})() for seed in (11, 23, 47))
        policy = self.reader.Policy("selected", models, Vocabulary())
        text = "A stand held an apple and 3 cones. Fruit?"
        tags = [0]*len(self.reader.reader.tokens(text))
        tags[3] = 1
        votes = [(True, tags), (True, tags), (False, [0]*len(tags))]
        with patch.object(self.reader, "vote", side_effect=votes):
            counted = self.reader.resolve(text, policy)
        self.assertEqual([part[:2] for part in counted.parts], [(1, "apple"), (3, "cones")])
        with patch.object(self.reader, "vote", return_value=(False, tags)):
            self.assertIsNone(self.reader.resolve(text, policy))

    def test_only_adjacent_unanswered_messages_are_available(self):
        scene = "2 apples, 3 cones."
        question = "Fruit?"
        chat = self.reader.factory(self.policy)
        # Isolate the existing fallback boundary. Other Chat paths
        # may handle an intervening turn without calling the reader.
        def route(raw, key):
            if raw == "handled":
                return self.answer("OK")
            return chat._proposal(raw) or self.answer("No answer")

        with patch.object(chat, "_route", side_effect=route):
            chat.reply(scene)
            self.assertEqual(chat.reply(question), "2")
            self.assertEqual(chat.candidate.trace["source"], scene)
            self.assertIn(scene, chat.basis)
            self.assertEqual(chat.reply(question), "No answer")
            for intervening in ("reset", "handled", "", "unrelated", "x"*601):
                chat.reply(scene)
                chat.reply(intervening)
                self.assertEqual(chat.reply(question), "No answer", intervening)
                self.assertIsNone(chat.candidate.trace)

    def test_ordered_reviews_and_controls_include_failures(self):
        result = json.loads((ROOT/"results/count_source_score.json").read_bytes())
        for k, pin in (("inputs", self.score.INPUT), ("key", self.score.KEY),
                       ("review", self.score.REVIEW), ("visible", self.score.VISIBLE)):
            self.assertEqual(result[k], pin)
        ordered = []
        for group, pairs in (("opened", 10), ("fresh", 1)):
            table = result[group]
            self.assertEqual(table["ceiling"]["pairs"], pairs)
            self.assertEqual(table["split"]["single"]["strict"]["right"], 0)
            self.assertEqual(table["removed"]["selected"]["strict"]["right"], 0)
            for mode in ("split", "joined", "removed"):
                runs = table[mode]
                self.assertEqual(set(runs), self.score.READERS)
                self.assertEqual(dict(runs["selected"], timing=None), dict(runs["torch"], timing=None))
                ordered.extend([group, mode, a, v["digest"]] for a, v in sorted(runs.items()))
        digest = self.score.loss.role_session._digest(ordered+[result["qwen"]["digest"]])
        self.assertEqual(digest, self.score.ORDERED)
        split = result["fresh"]["split"]
        self.assertEqual(split["selected"]["strict"]["right"], 6)
        self.assertEqual(split["symbolic"]["strict"]["right"], 9)
        self.assertEqual(split["selected"]["supported_pairs"], 1)
        self.assertEqual(split["selected"]["strict"]["unsupported"], [14, 15, 22])
        self.assertEqual(result["qwen"]["visible"]["right"], 2)
        self.assertEqual(result["qwen"]["reviewed"]["right"], 1)

    def test_checked_rejects_reordered_inputs(self):
        policy = self.reader.Policy("symbolic", (), Vocabulary())
        pair = ("2 apples, 3 cones.", "Fruit?")
        session = self.score.capture.session(self.reader.factory(policy), pair)
        runs = {arm: [session] for arm in self.score.READERS}
        capture = dict(fits=self.score.panels.PINS["masked"],
                       runs={k: runs for k in ("split", "joined", "removed")})
        with self.assertRaisesRegex(ValueError, "turn order"):
            self.score.checked(capture, [pair[::-1]], [2], [], policy.index)


class RetentionTests(unittest.TestCase):
    def test_native_and_torch_preserve_public_answers_and_earlier_controls(self):
        def read(name):
            return json.loads((ROOT/f"results/count_source_{name}.json").read_bytes())

        a, b = read("selected"), read("torch")
        self.assertEqual(a["older"], b["older"])
        self.assertEqual(a["public"]["scripts"], b["public"]["scripts"])
        self.assertEqual(a["public"]["scripts"]["lost"], [])
        scores = a["public"]["overall"]
        self.assertEqual(scores["candidate"]["outputs_sha256"],
                         b["public"]["overall"]["candidate"]["outputs_sha256"])
        self.assertEqual(scores["unscored_to_wrong_number"], 99)
        self.assertEqual(scores["candidate"]["correct"], 723)
        self.assertEqual(scores["candidate"]["total"], 1750)
