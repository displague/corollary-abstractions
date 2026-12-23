"""Synthetic ownership proposals and independent trace/citation checks."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import claim_checks as checks


class TestClaims(unittest.TestCase):
    def setUp(self):
        self.h = ["Ana and Ben listed Red and Blue.", "Ana took Red and Ben took Blue.",
                  "Red has 3 glass coins.", "Blue has 9 glass coins.",
                  "How many glass coins did Ana take?", "Why?"]
        self.a = lambda turn, name, start=0: [turn, self.h[turn].index(name, start),
                                                self.h[turn].index(name, start)+len(name)]
        a = self.a
        self.local = [a(1, s) for s in ("Ana", "Ben", "Red", "Blue")]
        self.listed = [a(0, s) for s in ("Ana", "Ben", "Red", "Blue")]
        frame = dict(links=[self.local], support=[[3,4]],
                     predicates=[[a(1,"took"),a(1,"took",10),1]], who=0,
                     sources=[None]*6+[a(2,"3"),a(2,"coins"),a(3,"9"),a(3,"coins")],
                     marks=[a(2,"Red"),a(3,"Blue")],
                     answers=[None,None,[[self.local[0],a(2,"3"),3,False],
                                          [self.local[1],a(3,"9"),9,False]],None])
        other = dict(frame, links=[self.listed], support=[], predicates=[])
        self.row = dict(frames=[other,frame], gap="competing", cautions=[], ask="Which assignments still apply?",
                        routes=dict(selected=0))
        self.variant = dict(paths=[dict(query=dict(choices=[dict(term=a(4,"glass coins"))]))])
        self.decision = dict(strong=[1], sole=1, direct=1, bare=None,
                             lists=[dict(members=self.listed, joins=[[a(0,"and"),10],[a(0,"and",15),10]])],
                             contested=[], remaining=[],
                             off=dict(id=None,stop="Budget",checks=2,requests=0,failed=[[0,1,0]],
                                      removed=[],pending=[],live=[0,1]),
                             on=dict(id=1,stop="Equivalent",checks=3,requests=1,failed=[[0,1,0]],
                                     removed=[[0,1]],pending=[],live=[1]),
                             spoken=["If Ana received Red, I get 3 glass coins.",
                                     "I paired Ana with Red in message 2. Message 3 gives 3 glass coins."],
                             ask=None)

    def audit(self, external=False):
        return checks.audit(self.h,self.row,self.variant,self.decision,external=external)

    def test_list_and_reconsideration(self):
        self.audit()
        with patch.object(checks,"conjunctions",return_value={"and":10}), \
                patch.object(checks.action_checks,"supports",return_value={"took":[3,4]}):
            self.audit(external=True)
            self.decision["lists"][0]["joins"][0][1] = 12
            with self.assertRaises(ValueError):
                self.audit(external=True)

    def test_bare_list_requires_exactly_six_tokens(self):
        self.h[0] = "Ana and Ben; Red and Blue."
        spans = [self.a(0, word) for word in ("Ana", "Ben", "Red", "Blue")]
        self.row["frames"][0]["links"] = [spans]
        self.decision["lists"] = [dict(members=spans,
                                       joins=[[self.a(0,"and"),10],[self.a(0,"and",12),10]])]
        self.decision["bare"] = 1
        self.audit()
        self.decision["bare"] = None
        with self.assertRaises(ValueError):
            self.audit()

    def test_review_provenance_and_speech(self):
        self.audit()
        for change in (
            lambda d: d["off"].update(id=1),
            lambda d: d["on"].update(checks=2),
            lambda d: d["on"].update(failed=[]),
            lambda d: d["on"].update(removed=[]),
            lambda d: d["lists"][0]["joins"][0].__setitem__(0,self.a(0,"listed")),
            lambda d: d["spoken"].__setitem__(0,"If Ben received Red, I get 3 glass coins."),
            lambda d: d["spoken"].__setitem__(0,"If Ana received Red, I get 3 coins."),
        ):
            saved = deepcopy(self.decision)
            change(self.decision)
            with self.assertRaises(ValueError):
                self.audit()
            self.decision = saved

    def test_extra_mentions_and_unexplored_candidates(self):
        self.audit()
        self.h[2] += " Ana."
        with self.assertRaises(ValueError):
            self.audit()
        self.h[2] = self.h[2].removesuffix(" Ana.")
        self.row["frames"].append(deepcopy(self.row["frames"][1]))
        with self.assertRaises(ValueError):
            self.audit()

    def test_review_stops_on_contested_owner_even_with_list(self):
        self.h[2] += " Ana."
        self.decision.update(direct=None, bare=None, contested=[self.a(2,"Ana")],
                             spoken=None, ask=self.row["ask"])
        self.decision["on"].update(id=None, stop="NoEvidence", checks=2,
                                   removed=[], live=[0,1])
        self.audit()
        self.decision["on"]["stop"] = "Equivalent"
        with self.assertRaises(ValueError):
            self.audit()

    def test_extra_marker_collision_is_contested(self):
        self.h[2] += " red."
        with self.assertRaises(ValueError):
            self.audit()

    def test_refusal_no_unit_and_empty_pool(self):
        self.variant["paths"][0]["query"]["choices"][0]["term"] = None
        self.decision.update(spoken=None, ask="Which exact unit is shared by the measurements and the question?")
        self.audit()
        self.row.update(frames=[], gap="links", ask="Which item did each person actually receive?")
        self.decision.update(strong=[], sole=None, direct=None, bare=None, lists=[], off=None, on=None, ask=self.row["ask"])
        self.audit()
        self.decision["ask"] = "Which rate?"
        with self.assertRaises(ValueError):
            self.audit()

    def test_corpus_majority_and_first_line(self):
        corpus = ["1\tand\t_\tCCONJ\t_\t_\t_\t_\t_\t_", "comment",
                  "1\tAND\t_\tCCONJ\t_\t_\t_\t_\t_\t_",
                  "1\tjot\t_\tCCONJ\t_\t_\t_\t_\t_\t_",
                  "1\tand\t_\tNOUN\t_\t_\t_\t_\t_\t_"]
        checks.conjunctions.cache_clear()
        try:
            with patch.object(checks.action_checks,"corpus",return_value=corpus):
                self.assertEqual(checks.conjunctions(),{"and":1})
        finally:
            checks.conjunctions.cache_clear()
