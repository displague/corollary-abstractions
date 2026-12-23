"""Rebuild the lessons and audit the pinned public and blinded comparisons offline."""
from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def result(name):
    return json.loads((ROOT/"results"/(name+".json")).read_bytes())


class ReportTests(unittest.TestCase):
    def test_counted_phrases_and_missing_knowledge_are_separate(self):
        audit = result("inventory_loss")
        original = result("inventory_trial")
        for population, split, size in (("public", "public", 250), ("independent", "fresh", 20)):
            group = audit[population]
            self.assertEqual(sum(group["stages"].values()), size)
            self.assertEqual(group["methods"]["normal"]["outcomes"],
                             original[split]["agreement"]["outcomes"][:size])
        methods = audit["independent"]["methods"]
        self.assertEqual(methods["bypass"]["parsed_pairs"], 0)
        self.assertEqual(methods["phrases"]["both"], 3)
        self.assertEqual(methods["heads"]["both"], 4)
        self.assertEqual(methods["heads"]["stages"]["wrong"], 3)
        self.assertEqual(audit["plain"], audit["through_chat"])
        self.assertTrue(audit["plain"]["control-negation"]["unsupported"])

    def test_native_replay_preserves_fallbacks_and_script_failures(self):
        transfer = result("inventory_transfer")
        for arm, right, extra_wrong in (("original", 688, 2), ("repeat", 685, 2),
                                        ("diverse", 656, 2), ("masked", 657, 5)):
            saved = result("inventory_opened_"+arm)
            self.assertEqual(saved["pins"], transfer["receipts"])
            self.assertEqual(saved["parity"]["proposal_mismatches"], 0)
            left, right_run = (saved["through"][k] for k in ("torch", "rust"))
            self.assertEqual(left["chat"], right_run["chat"])
            a, b = left["public"], right_run["public"]
            self.assertEqual(a["scripts"], b["scripts"])
            self.assertEqual(b["scripts"]["total"], 16)
            self.assertEqual(b["scripts"]["lost"], [])
            metrics = b["overall"]
            self.assertEqual(metrics["unscored_to_wrong_number"], extra_wrong)
            self.assertEqual(metrics["candidate"]["correct"], right)
            self.assertEqual(metrics["candidate"]["total"], 1750)
            for k in ("candidate", "default"):
                self.assertEqual(a["overall"][k]["outputs_sha256"], metrics[k]["outputs_sha256"])
        for rows in transfer["chat"].values():
            self.assertEqual(dict(rows["torch"], timing=None), dict(rows["masked"], timing=None))
        single, split = (transfer["chat"][s]["masked"] for s in ("single", "split"))
        self.assertEqual(single["evidence"]["exact"], 2)
        self.assertEqual(single["strict"]["wrong"], 3)
        self.assertEqual(split["strict"]["unscored"], 32)
        self.assertEqual(transfer["shared"]["reviewed"]["right"], 6)
        self.assertEqual(transfer["numeric"]["reviewed"]["right"], 2)
        self.assertEqual(transfer["supplied_codes"].count("+"), 22)
        self.assertEqual(transfer["sum_codes"], "-"*32)


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inventory_score
        cls.score = inventory_score

    def test_treatments_keep_every_count_and_role(self):
        fit = self.score.panels.fit
        old = list(fit.reader.generated())
        for arm in fit.ARMS:
            ledger = ROOT/"results"/f"inventory_context_{arm}.json"
            raw = ledger.read_text(encoding="utf8").encode()
            self.assertEqual(sha256(raw).hexdigest(), self.score.panels.PINS[arm])
            meta = json.loads(raw)
            rows = list(fit.examples(arm))
            self.assertEqual(len(rows), 4800)
            self.assertEqual(rows[len(old):], old)
            self.assertEqual(fit.digest(rows), meta["source"])
            self.assertEqual({f"words-{s}" for s in fit.reader.SEEDS}, set(meta["weights"]))
            audit = self.score.lesson_audit(arm)
            self.assertEqual(audit, result("inventory_transfer")["lessons"][arm])
            self.assertEqual(audit["unusable_positives"], 0 if arm == "repeat" else 106)
            self.assertEqual(audit["encoded_overlap"], 0)

            def roles(row):
                words, y, tags = row
                return y, [(t, w if t == 1 else None) for t, w in zip(tags, words, strict=True) if t]

            for a, b in zip(rows[:len(old)], old, strict=True):
                self.assertEqual(roles(a), roles(b))

    def test_correct_number_with_different_membership_gets_no_credit_for_evidence(self):
        score = self.score
        rows = score.fresh.rows()
        keys = score.pinned("inventory_context_keys.json", score.KEY)
        truth, expected = score.labels(rows, keys)
        history = [[deepcopy(e)] for e in expected]
        history[0][0]["included"][0] ^= True
        result = score.evidence(history, truth, truth, expected)
        self.assertEqual((result["exact"], result["coincidental"], result["pairs"]), (31, 1, 15))
        keys[0]["items"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "Incorrect mention"):
            score.labels(rows, keys)

    def test_boolean_and_missing_outputs_cannot_pass_numeric_questions(self):
        score = self.score
        outcomes = score.summarize(["true", "false", "unknown"]+[None]*36+[7], [1]*39+[7])
        self.assertEqual((outcomes["right"], outcomes["wrong"], outcomes["unscored"]), (0, 2, 30))
        self.assertTrue(outcomes["arithmetic"])
        with self.assertRaises(ValueError):
            score.summarize([], [])

    def test_reply_permutation_cannot_reuse_the_review(self):
        data = {"runs": {"single": {"sessions": {}, "traces": {}}}}
        ref = {"records": [{"reply": "A", "ns": 1}, {"reply": "B", "ns": 2}]}
        before = self.score.captures(data, ref, ref)
        ref["records"][0]["ns"] = 99
        self.assertEqual(self.score.captures(data, ref, ref), before)
        ref["records"].reverse()
        self.assertNotEqual(self.score.captures(data, ref, ref), before)
        with self.assertRaisesRegex(ValueError, "ordered outcomes"):
            self.score.run(data, ref, ref)
