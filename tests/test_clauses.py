"""Whole histories and training-budget controls for the allocation comparison."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ClauseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import clause_fit
        import clause_score
        cls.train, cls.grade = clause_fit, clause_score

    def test_equal_budget_and_pinned_labels(self):
        vocab, cases, control, source = self.train.material()
        fit = self.train.fit
        record = self.grade.pinned(ROOT/"results/clause_fit.json", self.grade.capture.FIT)
        earlier = self.grade.pinned(ROOT/"results/query_fit.json", self.grade.capture.prior.prior.FIT)
        self.assertEqual(source["previous"], earlier["training"])
        self.assertEqual(source, record["training"])
        self.assertEqual(len(cases), len(control))
        self.assertEqual([y for _, y, _ in cases], [y for _, y, _ in control])
        self.assertEqual(earlier["rows"]+source["added"], len(cases))
        for arm in self.grade.capture.ARMS:
            rows = control if arm == "repeat" else cases
            view = "ordered" if arm == "repeat" else arm
            self.assertEqual(fit.data(vocab, rows, view)[1], record["data"][arm])
        self.assertEqual(record["data"]["ordered"]["forced"], 0)
        self.assertGreaterEqual(record["data"]["blind"]["forced"], 1920)
        for seed in fit.SEEDS:
            specs = [record["weights"][f"{arm}-{seed}"] for arm in self.grade.capture.ARMS]
            self.assertEqual(len({s["initial"] for s in specs}), 1)
            self.assertEqual(len({s["sha256"] for s in specs}), 3)

    def test_reversals_and_position_only_control(self):
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        self.assertEqual(len(pairs), 6)
        # Even with the right opening and final question, treating the first
        # amount as the user's cannot solve a complete paired reversal.
        codes = []
        for lines, k in zip(rows, keys, strict=True):
            n = None
            if k["kind"] in self.grade.PEOPLE:
                i = self.grade.PEOPLE.index(k["kind"])
                amount = self.grade.chat.parse(lines[1]).values[i]
                n = self.grade.opening(lines, k).compute(amount)[0]
            codes.append(self.grade.query_score.code(n, k))
        stats = self.grade.summarize("".join(codes), keys, pairs)
        self.assertEqual(stats["personal"]["right"], 12)
        self.assertEqual(stats["personal_reversals"], 0)
        self.assertEqual(stats["assignment_pairs"], 0)
        with self.assertRaises(ValueError):
            self.grade.labels(rows[:-1])

    def test_partial_success_does_not_complete_a_full_family(self):
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        codes = ["." if key["answer"] is None else "+" for key in keys]
        full = self.grade.summarize("".join(codes), keys, pairs)
        self.assertEqual((full["personal_reversals"], full["complete"]), (6, 12))
        codes[pairs[0][0]["user"]] = "?"
        codes[pairs[1][1]["missing"]] = "!"
        partial = self.grade.summarize("".join(codes), keys, pairs)
        self.assertEqual((partial["personal_reversals"], partial["complete"]), (5, 10))
        self.assertEqual(partial["extra"], 1)

    def test_posthoc_shortcut_limits_what_these_reversals_can_show(self):
        # Evaluation only. Discard actions and align mentions with numbers
        # by order. Supply the opening and the personal-question subset.
        rows = self.grade.capture.schedules()["blind"]
        keys, pairs = self.grade.labels(rows)
        owners = {"i": "user", "you": "assistant"}
        targets = dict(owners, my="user", your="assistant")
        for pair in pairs:
            for group in pair:
                for person in self.grade.PEOPLE:
                    index = group[person]
                    lines, key = rows[index], keys[index]
                    assignment = self.grade.chat.parse(lines[1])
                    mentions = [owners[w] for w in assignment.words if w in owners]
                    amounts = dict(zip(mentions, assignment.values, strict=True))
                    self.assertEqual(amounts, {k: key[k] for k in self.grade.PEOPLE})
                    words = self.grade.capture.fit.tokens(lines[2], key["source"], key["output"])
                    who, = {targets[w] for w in words if w in targets}
                    self.assertEqual(who, person)
                    problem = self.grade.opening(lines, key)
                    self.assertEqual(problem.compute(amounts[who])[0], key["answer"])
