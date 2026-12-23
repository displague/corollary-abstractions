"""Synthetic speech and unit evidence. No licensed corpus needed."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import expression_checks as checks
import expression_measurement as reader
import edge_checks
from route_checks import tokens


class TestUnitProposals(unittest.TestCase):
    def setUp(self):
        self.history = ["3 blue cases", "2 blue cases", "blue cases?", "Why?"]
        self.spans = [[2,0,10],[0,2,12],[1,2,12]]
        self.refs = [[2,5,10],[0,7,12],[1,7,12]]
        self.proposal = dict(shared=self.spans,overflow=False,
                             edges=[[[2,0,4],[2,5,10],[.7,.8,.9,.6]]],
                             choices=[dict(term=self.spans[0],sources=self.spans,lineage=i,families=2)
                                      for i in [1,2,2,2,2,2]],
                             guarded=self.spans[0])

    def check(self):
        return checks.audit_term(self.history,tokens(self.history),self.refs,self.proposal,False)

    def test_duplicate_lineage_and_unsupported_expansion(self):
        self.check()
        for field,value in (("families",6),("lineage",3),("term",[2,5,10])):
            saved = deepcopy(self.proposal)
            self.proposal["choices"][4][field]=value
            with self.assertRaises(ValueError):
                self.check()
            self.proposal=saved

    def test_either_source_rejects_changed_modifier(self):
        self.check()
        for i in range(2):
            self.history[i] = self.history[i].replace("blue","grey")
            with self.assertRaises(ValueError):
                self.check()
            self.history[i] = self.history[i].replace("grey","blue")

    def test_edge_address_and_score(self):
        self.check()
        self.proposal["edges"][0][2][0]=float("nan")
        with self.assertRaises(ValueError):
            self.check()
        self.proposal["edges"][0][2][0]=.7
        self.proposal["edges"][0][0][0]=1
        with self.assertRaises(ValueError):
            self.check()

    def test_snapshot_contract(self):
        weights=reader.frozen()
        self.assertEqual([len(m) for m in edge_checks.unpack(weights)], [273]*3)
        for bad in (weights+" 0", " ".join(weights.split()[:-1]), weights.replace(" 11 "," 12 ")):
            with self.assertRaises(ValueError):
                edge_checks.unpack(bad)


    def test_reply_cannot_substitute_owner_or_rate(self):
        h=["Each box has 7 wax crayons.","A has 3 boxes.","Jo has A.","Question","Why?"]
        f=dict(marks=[[1,0,1]],sources=[None]*3+[[0,5,8],[0,13,14],None,[1,6,7],[1,8,13],None])
        claim=[[2,0,2],[1,6,7],21,True]
        reply="If Jo received A and the rate for “box” is 7 wax crayons per unit, I get 21 wax crayons."
        why=("I paired Jo with A in message 3. Message 2 gives 3 boxes."
             " With the rate from message 1, 3 × 7 = 21 wax crayons.")
        checks.verify_reply(h,f,claim,"wax crayons",[reply,why])
        for a,b in ((reply.replace("Jo","Bo"),why),(reply.replace("7","6"),why),
                    (reply,why.replace("message 1","message 3"))):
            with self.assertRaises(ValueError):
                checks.verify_reply(h,f,claim,"wax crayons",[a,b])
