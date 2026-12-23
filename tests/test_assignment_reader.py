"""Test the boundary between neural links, attributed premises and correct answers."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))
import assignment_scores as scores
import balanced_scores as balanced
import system_evaluation as runner

try:
    import torch
    import assignment_reader as net
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    torch = None


class AssignmentEvidence(unittest.TestCase):
    def test_matched_cues_and_unresolved_order(self):
        rows, keys, seals = balanced.load()
        self.assertEqual(len(seals), 22)
        order = balanced.order(rows, keys)
        self.assertEqual(sorted(order), list(range(36)))
        self.assertTrue(all(keys[j]["answer"] is None for j in order[24:]))
        rows[0][1] = "For " + rows[0][1]
        with self.assertRaisesRegex(ValueError, "cue"):
            balanced.order(rows, keys)

    def test_matched_grading_separates_numeric_and_verified(self):
        lines, keys, _ = balanced.load()
        answers = [["", "", f"I get {k['answer']} {k['unit']} from 2 × 3." if k["answer"] else ""]
                   for k in keys]
        states = [[None]*3 for _ in keys]
        result = balanced.score(lines, answers, states, keys)
        self.assertEqual(result["complete"], list(range(1, 13)))
        self.assertEqual(result["strict"], [])
        self.assertEqual(result["seal"], scores.cases.suite.digest(list(zip(answers, states))))
        answers[2][-1] = "Did you mean 3?"
        result = balanced.score(lines, answers, states, keys)
        self.assertEqual(result["unknown"][0], "d")
        self.assertNotIn(1, result["complete"])

    def test_multiword_grader(self):
        self.assertEqual(scores.result_pair("I get 104 jars of preserves from 32 × 13 ÷ 4."),
                         (104, "jars of preserves"))
        for text in ("32 jars of preserves", "I get 3 jars of pears from 4 × 3. Or 6?",
                     "Is it 104 jars of preserves?", "I get 104 jars from 4."):
            self.assertEqual(scores.result_pair(text), (None, None))

    def test_wrong_keys(self):
        lines, keys, _ = scores.load()
        keys[1]["answer"] += 1
        with self.assertRaises(ValueError):
            scores.validate(lines, keys)
        keys[1]["answer"] -= 1
        keys[24]["owners"] = {"somebody": 12}
        with self.assertRaises(ValueError):
            scores.validate(lines, keys)

    def test_independent_link_and_proof_check(self):
        lines, keys, _ = scores.load()
        replies = [["", "", ""] for _ in keys]
        states = [[None]*3 for _ in keys]

        def q(turn, n, u):
            return list(scores.premise(lines[0], turn, n, u))

        replies[0][-1] = "I get 35 skeins from 14 × 5 ÷ 2."
        frame = dict(amounts=[["name:velunith", q(2, 14, "spools")]],
                     rates=[[q(1, 5, "skeins"), q(1, 2, "spools")]],
                     claim=["name:velunith", "35"], proof=[[2, 1], [1, 1], [1, 2]])
        states[0][-1] = ["deferred", frame]

        def checked():
            return scores.score(lines, replies, states, keys)

        self.assertEqual(checked()["verified"], [1])
        self.assertEqual(scores.premise(["One lot contains 24 logs."], 1, 24, "logs"),
                         (1, 2, (17, 19), 24, "logs", 4))
        for field in ("amounts", "rates"):
            changed = deepcopy(frame)
            changed[field][0][1][5] = 99999
            states[0][-1] = ["deferred", changed]
            self.assertEqual(checked()["incorrect_sources"], [1])
            self.assertEqual(checked()["verified"], [])
        for field in ("amounts", "rates"):
            changed = deepcopy(frame)
            changed[field][0][1][2] = (0, 1)
            states[0][-1] = ["deferred", changed]
            self.assertEqual(checked()["incorrect_sources"], [1])
            self.assertEqual(checked()["verified"], [])
        states[0][-1] = ["deferred", frame]
        frame["proof"].reverse()
        self.assertEqual(checked()["incorrect_sources"], [1])
        frame["proof"].reverse()
        frame["claim"][0] = "name:kraveli"
        self.assertEqual(checked()["wrong_owner"], [1])
        self.assertEqual(checked()["verified"], [])
        frame["amounts"].append(["name:kraveli", q(2, 14, "spools")])
        states[0][1] = ["deferred", frame]
        states[-1][1] = ["deferred", frame]
        row = checked()
        self.assertEqual((row["correct_links"], row["wrong_links"], row["unsupported_links"]), (1, 3, 2))
        self.assertEqual(row["bad_write_histories"], [1, 32])
        self.assertEqual(row["unsupported_histories"], [32])

    def test_saved_report(self):
        record = runner.saved(assignments=True)
        _, _, seals = scores.load()
        self.assertEqual(len(seals), 22)
        for name, result in record["evidence"]["results"].items():
            self.assertEqual(sum(g["histories"] for g in record["costs"][name]["groups"].values()), 2032)
            self.assertEqual(sum(g["turns"] for g in record["costs"][name]["groups"].values()), 2714)
            self.assertEqual(len(result["balanced"]["unknown"]), 12)
            row = result["assignments"]
            self.assertEqual(row["seal"], seals[name])
            self.assertEqual(len(row["unit_hits"]), 24)
            self.assertEqual(len(row["unknown"]), 8)
            self.assertLessEqual(len(row["verified"]), row["number_and_unit"])
        learned = record["evidence"]["results"]["learned"]["assignments"]
        self.assertEqual((learned["pairs_with_unit"], learned["numeric"]["wrong"]), (4, 1))
        self.assertEqual(learned["bad_write_histories"], [19])
        study = json.loads((HERE/"results/assignment_diagnostic.json").read_bytes())["fresh"]
        self.assertEqual(study["training_overlap"]["count"], 0)
        self.assertEqual(study["panels"]["posthoc"]["complete"], 12)
        self.assertEqual(study["panels"]["posthoc"]["withheld"], 8)


@unittest.skipIf(torch is None, "requires Torch")
class AssignmentMapping(unittest.TestCase):
    def setUp(self):
        for source in ("common", "english"):
            context = patch.object(net.dr, source, return_value=set())
            context.start()
            self.addCleanup(context.stop)
        self.line = net.dr.scan("Jano lent 16 cups to Voki, keeping 33 cups.", ("cups",))

    def test_spelling_and_value_are_external(self):
        alt = net.dr.scan("Zuri lent 9 bags to Qira, keeping 4 bags.", ("bags",))
        self.assertEqual(net.features(self.line), net.features(alt))
        self.assertEqual(len(net.features(alt)), 4)
        self.assertEqual(net.features(net.dr.scan("Zuri kept 4 bags.")), ())
        row = net.decision(alt, torch.tensor([[0, 2, 0], [1, 0, 0]]))
        self.assertEqual([(n.value, who) for n, who in row.links], [(9, "name:qira"), (4, "name:zuri")])
        for literal, _ in row.links:
            self.assertEqual(alt.raw[slice(*literal.span)], str(literal.value))

    def test_ties_duplicated_owners_and_nonassertions(self):
        for a in ([2, 2, 1], [2, 0, 0], [1, 0, 2]):
            self.assertEqual(net.decision(self.line, torch.tensor([a, [2, 0, 0]])), net.dr.SKIP)
        for t in (torch.zeros(3, 2), torch.full((2, 3), float("nan"))):
            with self.assertRaises(ValueError):
                net.decision(self.line, t)

    def test_require_hold_vote_and_whole_assignment_agreement(self):
        dr = net.dr
        actions = torch.zeros(1, len(dr.ACTIONS))
        tags = torch.zeros(1, dr.WIDTH, len(dr.TAGS))
        old = Mock(vocab={}, return_value=(actions, tags))
        scorer = Mock(vocab={}, return_value=torch.tensor([[[0, 2, 0], [2, 0, 0]]]))
        panel = net.Panel([scorer])
        for action in (None, "skip", "revise"):
            actions.zero_()
            if action:
                actions[0, dr.ACTIONS.index(action)] = 1
            panel([old], self.line)
        scorer.assert_not_called()
        actions.zero_()
        actions[0, dr.ACTIONS.index("hold")] = 1
        result = panel([old], self.line)
        self.assertEqual(result.kind, "hold")
        scorer.assert_called_once()
        self.assertEqual(net.majority([result, dr.SKIP, dr.Decision("revise")]), dr.SKIP)
        self.assertEqual(net.majority([result, dr.SKIP, result]), result)


if __name__ == "__main__":
    unittest.main()
