"""Budget, independent inputs and denominator checks for ADR 0149."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class NamedHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import people_score
        cls.grade = people_score
        cls.fit = people_score.capture.fit

    def test_equal_budget_and_training_inputs(self):
        if not (self.fit.mention_ewt.ARCHIVE/"en_ewt-ud-train.conllu").is_file():
            self.skipTest("Offline EWT train required")
        vocab, views, source = self.fit.material()
        receipt = self.grade.pinned(ROOT/"results/people_fit.json", self.grade.capture.FIT)
        prior = self.grade.pinned(ROOT/"results/clause_fit.json", self.grade.capture.prior.FIT)
        self.assertEqual(source["previous"], prior["training"]["inputs"])
        self.assertEqual(source, receipt["training"])
        self.assertEqual(receipt["rows"], prior["rows"]+source["added"])
        self.assertEqual(self.fit.prior.digest(vocab), receipt["vocab"])
        for arm, rows in views.items():
            self.assertEqual(len(rows), receipt["rows"])
            _, stats = self.fit.prior.data(vocab, rows, "ordered")
            self.assertEqual(stats, receipt["data"][arm])
        self.assertEqual([r[1:] for r in views["ordered"]], [r[1:] for r in views["collapsed"]])
        for seed in self.fit.SEEDS:
            specs = [receipt["weights"][f"{arm}-{seed}"] for arm in self.fit.ARMS]
            self.assertEqual(len({s["initial"] for s in specs}), 1)
            self.assertEqual(len({s["sha256"] for s in specs}), 3)

    def test_one_assignment_pair_still_collides_after_name_repair(self):
        if not (self.fit.mention_ewt.ARCHIVE/"en_ewt-ud-train.conllu").is_file():
            self.skipTest("Offline EWT train required")
        vocab, _, _ = self.fit.material()
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        for arm in self.fit.ARMS:
            collisions = []
            for pair in pairs:
                ids = []
                for part in pair:
                    i = part["whole"]
                    seq, _ = self.fit.anonymize(rows[i][1], keys[i]["source"], keys[i]["output"], arm)
                    ids.append(self.fit.prior.encode(seq, vocab, "ordered"))
                if ids[0] == ids[1]:
                    collisions.append(sorted(part["whole"]+1 for part in pair))
            self.assertEqual(collisions, [[31, 59]])

    def test_reversal_and_abstention_denominators(self):
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        codes = ["." if k["answer"] is None else "+" for k in keys]
        full = self.grade.summarize("".join(codes), keys, pairs)
        self.assertEqual((full["right"], full["quiet"]), (48, 24))
        self.assertEqual((full["complete"], full["personal_reversals"]), (12, 6))
        part = pairs[0][0]
        person = next(k for k in part if k not in self.grade.OTHERS)
        codes[part[person]] = "?"
        codes[pairs[1][0]["absent"]] = "!"
        after = self.grade.summarize("".join(codes), keys, pairs)
        self.assertEqual((after["complete"], after["personal_reversals"]), (10, 5))
        self.assertEqual((after["unanswered"], after["extra"]), (1, 1))
        with self.assertRaises(ValueError):
            self.grade.labels(rows[:-1])

    def test_same_first_mentions_cannot_solve_both_assignments(self):
        import people_audit
        import people_lessons
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        self.assertFalse({n.casefold() for n in people_lessons._NAMES} & {k["target"] for k in keys})
        for pair in pairs:
            left, right = [part["whole"] for part in pair]
            orders = [people_audit.symbolic(rows[i], keys[i])["order"] for i in (left, right)]
            self.assertEqual(orders[0], orders[1])
            want = [people_audit.links(rows[i], keys[i]) for i in (left, right)]
            self.assertEqual(want[0], want[1][::-1])
