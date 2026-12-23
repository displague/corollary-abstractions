"""Keep refusals from a truncated search distinct from supported claims."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import claim_study as study


class ClaimStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = study.prior.owner.saved()
        r = study.prior.previous.run(a, saved=True)
        e = study.prior.run(a, r, saved=True)
        cls.data = study.run(a, r, e, saved=True)["evidence"]

    def test_complete_conflicts_were_never_exercised(self):
        item = self.data["claims"]
        s = item["scores"]
        self.assertEqual(s["partial"], list(range(3, 40, 4)))
        self.assertEqual(s["policies"]["text"]["on"]["counts"], dict(c=12, u=8, a=20))
        for i in s["partial"]:
            self.assertIsNone(item["claims"][i]["spoken"])
            self.assertEqual(item["claims"][i]["on"]["removed"], [])

    def test_no_free_gain_for_search(self):
        for name, item in self.data.items():
            if name == "contrast":
                continue
            for p in item["scores"]["policies"].values():
                self.assertEqual(p["direct"], p["on"])
        p = self.data["claims"]["scores"]["policies"]["text"]
        self.assertEqual((p["order"]["counts"]["x"], p["bare"]["strict"], p["off"]["strict"]),
                         (8, 0, 0))
        self.assertEqual(p["on"]["pairs"], [0, 4, 8, 10, 12, 18])
        self.assertEqual(p["filtered"]["strict"], 16)

    def test_preserve_open_losses(self):
        def policy(name):
            return self.data[name]["scores"]["policies"]["text"]
        self.assertEqual(policy("mixed")["on"]["losses"], [2, 3, 6])
        self.assertEqual(policy("expressions")["on"]["strict"], 18)
        self.assertEqual(policy("paired")["filtered"]["counts"]["w"], 3)
        self.assertEqual(policy("paired")["filtered"]["counts"]["x"], 1)

    def test_require_independent_owner_agreement(self):
        keys, second = study.part("key"), study.part("second")
        second[0]["other_source"] = keys[0]["target_source"]
        with self.assertRaises(ValueError):
            study.prior.grader.read_verified(keys, second)
