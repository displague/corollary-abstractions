"""Synthetic report pairs exercise both evidence paths and bounded refusals."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import report_pair_checks as checks


def fixture():
    h = ["A box has 4 coins.", "Red has 2 box.", "Blue has 8 coins.",
         "Ivy took Red and Kai took Blue.", "Kai took Red and Ivy took Blue.",
         "How many coins did Ivy get?", "Why?"]
    def a(turn, name, start=0):
        pos = h[turn].index(name, start)
        return [turn, pos, pos+len(name)]
    heads = [dict(number=a(t, n), word=a(t, w), score=1.0)
             for t, n, w in ((0, "4", "coins"), (1, "2", "box"), (2, "8", "coins"))]
    path = dict(heads=[1,2], unit=a(5,"coins"), rate=0, base=a(0,"box"),
                via=[True,False], score=3.0, linked=True, witnesses=[])
    row = dict(routes=dict(selected=0,incomplete=False,paths=[path]),
               pool=dict(heads=heads,morphology=[]), frames=[])
    readings = []
    for t, bit in ((3,0),(4,1)):
        anchors = [a(t, v) for v in ("Ivy","Kai","Red","Blue")]
        first = a(t,"took")
        second = a(t,"took",first[2])
        support = [[first,second,7]] if bit == 0 else [[second,first,7]]
        readings.append(dict(target=a(5,"Ivy"),marks=[a(1,"Red"),a(2,"Blue")],
                             links=anchors,side=bit,predicates=support,
                             answers=[[anchors[i],heads[1+(i^bit)]["number"],8,(i^bit)==0]
                                      for i in (0,1)]))
    return h,row,dict(gap=None,groups=1,windows=2,readings=readings,pairs=[[0,1]],
                      supported=[0],structure=0,grammar=0,
                      ask="Which report should I use for Ivy, the one assigning Red or the one assigning Blue?")


class ReportPairs(unittest.TestCase):
    def test_equal_values_preserve_both_sources(self):
        h,row,report = fixture()
        checks.audit(h,row,report,external=False)
        for change in (
            lambda x: x["readings"][1]["answers"][0].__setitem__(1,x["readings"][0]["answers"][0][1]),
            lambda x: x["readings"][0]["answers"][0].__setitem__(2,9),
            lambda x: x["readings"][0]["answers"][0].__setitem__(3,False),
            lambda x: x["readings"][0]["predicates"][0].__setitem__(1,x["readings"][0]["predicates"][0][0]),
            lambda x: x["readings"][1].update(predicates=[]),
            lambda x: x["readings"][0].update(side=1),
            lambda x: x.update(pairs=[[0,0]]),
            lambda x: x.update(grammar=None),
            lambda x: x.update(groups=2),
            lambda x: x.update(ask=None),
        ):
            changed = deepcopy(report)
            change(changed)
            with self.assertRaises(ValueError):
                checks.audit(h,row,changed,external=False)

    def test_external_checks_witness_and_missing_predicate(self):
        h,row,report = fixture()
        corpus = ["# comment"]*6 + ["1\ttook\t_\tVERB\t_\t_\t0\troot\t_\t_"]*2
        checks.predicate_lines.cache_clear()
        checks.action_checks.supports.cache_clear()
        try:
            with patch.object(checks.action_checks,"corpus",return_value=corpus), \
                 patch("route_checks.lexical_cues",return_value=(set(),{})):
                checks.audit(h,row,report,external=True)
                for reading in report["readings"]:
                    reading["predicates"] = []
                report.update(supported=[],grammar=None)
                checks.audit(h,row,report,external=False)
                with self.assertRaises(ValueError):
                    checks.audit(h,row,report,external=True)
        finally:
            checks.predicate_lines.cache_clear()
            checks.action_checks.supports.cache_clear()

    def test_refuses_on_route_or_window_limit(self):
        h,row,report = fixture()
        row["routes"]["incomplete"] = True
        empty = dict(gap="route",groups=0,windows=0,readings=[],pairs=[],supported=[],
                     structure=None,grammar=None,ask=None)
        checks.audit(h,row,empty,external=False)
        row["routes"]["incomplete"] = False
        h[3] = "Ivy Kai Red Blue "*35
        stopped = dict(empty,gap="windows",groups=1,windows=128)
        checks.audit(h,row,stopped,external=False)
        stopped["structure"] = 0
        with self.assertRaises(ValueError):
            checks.audit(h,row,stopped,external=False)

    def test_overlapping_windows_cannot_form_pair(self):
        h,row,_ = fixture()
        h[3] = "Ivy took Red and Kai took Blue and Ivy took Red."
        h[4] = "Ivy and Kai, Red and Blue."
        rows = checks.tokens(h)
        actual = checks.gather(rows,row["routes"]["paths"][0],row["pool"]["heads"],{})
        self.assertEqual(len(actual["readings"]),3)
        self.assertEqual(actual["pairs"],[])
        actual.update(structure=None,grammar=None,ask=None)
        checks.audit(h,row,actual,external=False)


if __name__ == "__main__":
    unittest.main()
