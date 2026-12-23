"""A unit proposal is not an answer to a person."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import expression_study as study


class ExpressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        actions = study.owner.saved()
        routes = study.previous.run(actions,saved=True)
        cls.report = study.run(actions,routes,saved=True)
        cls.fresh = cls.report["evidence"][study.FRESH]["scores"]

    def test_do_not_promote_posthoc_diagnostic(self):
        self.assertEqual(self.fresh["diagnostic"]["text"]["counts"],dict(c=24,x=1,u=7))
        self.assertEqual(self.fresh["gaps"],dict(competing=25,rate=7))
        for key in ("review","local","event"):
            for row in self.fresh["policies"][key].values():
                self.assertEqual((row["strict"],row["questions"]),(0,32))

    def test_report_filtered_control_separately(self):
        filtered = self.fresh["policies"]["filtered"]
        self.assertEqual((filtered["text"]["strict"],len(filtered["text"]["pairs"])),(20,10))
        self.assertEqual(filtered["guarded"]["strict"],16)
        self.assertEqual(filtered["agreement"]["strict"],2)
        self.assertEqual(filtered["token"]["strict"],2)

    def test_keep_open_gains_and_losses(self):
        old = self.report["evidence"][study.previous.FRESH]["scores"]["policies"]["review"]
        self.assertEqual(old["text"]["gains"],[6,7,19,28,29])
        self.assertEqual(len(old["guarded"]["gains"])-len(old["guarded"]["losses"]),3)

    def test_disputed_source_is_unscorable(self):
        keys = study.part("key")
        second = study.part("second")
        second[1]["target_source"] = second[1]["other_source"]
        with self.assertRaises(ValueError):
            study.grader.read_verified(keys,second)
