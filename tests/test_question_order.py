"""Check the frozen comparison without loading weights, archives or a reference model."""
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
RESULTS = EXPERIMENTS / "results"
SEEDS = (11, 23, 47)


def hits(status):
    return {i//2+1 for i in range(0, len(status), 2) if status[i:i+2] == "++"}


class RetainedOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((RESULTS / "question_order.json").read_bytes())
        cls.tiny = cls.data["tiny"]

    def test_signed_source_and_first_two_controls(self):
        text = (EXPERIMENTS / "direction_pairs.json").read_text(encoding="utf8")
        self.assertEqual(sha256(text.encode()).hexdigest(), self.data["source"])
        stories = json.loads(text)
        self.assertEqual(len(stories), 24)
        forward, scores = [], [0, 0, 0]
        for i, story in enumerate(stories):
            values = [int(n) for n in re.findall("[0-9]+", story["facts"])]
            self.assertEqual(len(values), 2 + (i >= 12))
            target = values[story["positive"]] - values[story["negative"]]
            self.assertNotEqual(target, 0)
            forward.append(target)
            delta = values[0] - values[1]
            for j, guess in enumerate((delta, -delta, abs(delta))):
                scores[j] += sum(guess == y for y in (target, -target))
        self.assertEqual(sum(y > 0 for y in forward), 12)
        self.assertEqual(scores, [16, 16, 16])

    def test_signed_counts_and_paired_agreement(self):
        signed = self.tiny["signed"]
        arms = ("words", "context", "shape", "zero", "statement", "query")
        self.assertEqual(set(signed), {f"{a}-{s}" for a in arms for s in SEEDS})
        for name, row in (signed | {"reference": self.data["reference"]}).items():
            status = row["status"]
            self.assertRegex(status, r"\A[+x-]{48}\Z")
            for k, code in zip(("right", "wrong", "unanswered"), "+x-"):
                self.assertEqual(row[k], status.count(code), name)
            self.assertEqual(row["pairs"], len(hits(status)), name)
            self.assertEqual(row["clean"], len(hits(status[:24])), name)
            self.assertEqual(row["distractor"], len(hits(status[24:])), name)
            if name == "reference":
                self.assertIsNone(row["exact"])
                self.assertIsNone(row["programs"])
                self.assertEqual(hits(status), {1, 11, 16})
            else:
                self.assertEqual(row["exact"], row["right"], name)
                self.assertEqual(row["programs"], row["pairs"], name)
                if not name.startswith("query-"):
                    self.assertEqual(row["pairs"], 0)
        self.assertEqual([hits(signed[f"query-{s}"]["status"]) for s in SEEDS],
                         [set(), {24}, {9, 17, 24}])

    def test_matched_training_and_prior_decisions(self):
        current = json.loads((RESULTS / "address_programs.json").read_bytes())
        prior = json.loads((RESULTS / "requested_programs.json").read_bytes())
        self.assertEqual(current["inputs"], prior["inputs"])
        self.assertEqual(set(current["weights"]), set(self.tiny["svamp"]))
        previous = json.loads((RESULTS / "question_contrasts.json").read_bytes())
        for seed in SEEDS:
            zero, words = f"zero-{seed}", f"words-{seed}"
            signed = self.tiny["signed"]
            self.assertEqual(signed[zero]["choices"], signed[words]["choices"])
            for mode in ("raw", "count"):
                self.assertEqual(self.tiny["svamp"][zero][mode], previous[mode][words])

    def test_public_denominators_and_direction_scores(self):
        results = self.tiny["svamp"]
        for arm, exact in (("zero", [0, 0, 1]), ("statement", [0, 0, 3]), ("query", [2, 3, 4])):
            runs = [results[f"{arm}-{seed}"] for seed in SEEDS]
            self.assertEqual([r["raw"]["pairs"]["direction"]["exact"] for r in runs], exact)
            for r in runs:
                self.assertEqual(r["changed_on_reversal"], 0)
                self.assertEqual(r["collisions"], dict(pair=1, direction=2 if arm == "query" else 35,
                                                        operation=0, operation_and_pair=0))
                for row in (r["raw"], r["count"]):
                    for label, expected in (("public", 1000), ("bound", 755), ("matched", 250)):
                        sub = row[label]
                        self.assertEqual(sub["total"], expected)
                        self.assertEqual(sum(sub[k] for k in ("right", "wrong", "unscored")), expected)
                        if label != "public":
                            self.assertEqual(sub["right"], sub["exact"] + sub["incidental"])
                    self.assertEqual(row["groups"]["total"], 117)
                    self.assertEqual(row["pairs"]["direction"]["total"], 63)


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class OrderFixtures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(EXPERIMENTS), *sys.path]):
            import question_order
        cls.q = question_order

    def test_reference_requires_exact_uncut_integer(self):
        for token in ("MISSING", "-2 coins", "3.0", "3\n-2", "1/2", "--4", ""):
            self.assertIsNone(self.q.strict(token, False))
        for token, value in ((" -2\n", -2), ("+17", 17), ("0", 0)):
            self.assertEqual(self.q.strict(token, False), value)
            self.assertIsNone(self.q.strict(token, True))

    def test_numeric_pair_can_mask_wrong_program(self):
        fwd, rev = (1, 0, 1), (1, 1, 0)
        answers = [(fwd, 2), (rev, -2)] * 2
        choices = [(2, fwd), (-2, (1, 1, 2)), (None, (3, 0, 1)), (2, fwd)]
        # A repeated value makes two distinct subtractions yield -2.
        result = self.q.signed(range(4), answers, choices.__getitem__)
        self.assertEqual(result["status"], "++-x")
        self.assertEqual((result["exact"], result["pairs"], result["programs"]), (1, 1, 0))
        reference = self.q.signed(range(4), answers, lambda i: (choices[i][0], None))
        self.assertEqual(reference["status"], result["status"])
        self.assertIsNone(reference["programs"])

    def test_last_sentence_can_separate_the_wrong_parts_of_the_request(self):
        prompt = "Kiru owns 9 stones and Tas owns 3 stones"
        question = "Subtract {} from {}."
        for before, after, conflicts in ((". ", "", 0), (" ", "", 1), (". ", " What is left?", 1)):
            rows = []
            for a, b, target in (("Tas", "Kiru", (1, 0, 1)), ("Kiru", "Tas", (1, 1, 0))):
                sample = self.q.addresses.prepare(prompt + before + question.format(a, b) + after)
                rows.append(SimpleNamespace(sample=sample, target=target))
            first, second = map(self.q.families.anonymous, rows)
            self.assertNotEqual(first, second)
            for arm in ("zero", "statement", "query"):
                model = SimpleNamespace(vocab={self.q.addresses.NUM: 2}, arm=arm)
                result = self.q.collisions(model, rows, [[0, 1]])
                self.assertEqual(result["direction"], conflicts if arm == "query" else 1)


if __name__ == "__main__":
    unittest.main()
