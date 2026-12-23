"""Synthetic ownership traces, including reversed labels and a separate dyad."""
from copy import deepcopy
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from action_checks import EWT, audit, corpus, supports


def fixture():
    h = ["A crate has 8 apples.", "Ruby holds 3 crate.", "Jade holds 24 apples.",
         "Alex got Jade.", "Blair got Ruby.", "How many apples did Alex get?", "Why?"]

    def at(i, word):
        a = h[i].index(word)
        return [i, a, a+len(word)]

    s = [at(5, "Alex"), at(5, "apples"), at(0, "crate"), at(0, "crate"),
         at(0,"8"), at(0,"apples"), at(1,"3"), at(1,"crate"), at(2,"24"),
         at(2,"apples"), at(3,"Alex"), at(4,"Blair")]
    pool = dict(heads=[dict(number=s[i], word=s[i+1], offset=1, score=1,
                            features=[["test", 1]], counts=None) for i in (4,6,8)],
                joins=[dict(rate=0, source=1, direct=2, base=s[3], requested=s[1],
                            witnesses=[])], morphology=[], incomplete=False)
    original = [[s[10],s[6],24,True],[s[11],s[8],24,False]]
    selected = [[s[10],s[8],24,False],[s[11],s[6],24,True]]
    trace = dict(stop="Budget", requests=0, checks=2, revised=[], removed=[], failed=[],
                 pending=[], live=[0,1])
    line = next(i for i, f in enumerate(corpus(), 1)
                if len(f.split("\t")) == 10 and f.split("\t")[1:2] == ["got"] and
                f.split("\t")[3] in ("VERB", "AUX"))
    frame = dict(sources=s, marks=[at(1,"Ruby"),at(2,"Jade")], who=0,
                 links=[[s[10],s[11],at(4,"Ruby"),at(3,"Jade")]],
                 predicates=[[at(3,"got"),at(4,"got"),line]], support=[supports()["got"]],
                 answers=[original,None,selected,selected],
                 alternatives=[original,selected],
                 traces=[trace,dict(trace,stop="Equivalent",requests=1,checks=3,
                                    revised=[[0,1]],removed=[[0,1]],live=[1])])
    row = dict(pool=pool, frames=[frame], selected={"review":0}, cautions=[], gap=None,
               spoken=["Alex has 24 apples.", "Alex has Jade, from message 3."])
    return h, row


@unittest.skipUnless(EWT.is_file(), "Needs pinned EWT archive")
class AuditTests(unittest.TestCase):
    def test_separate_dyads_and_equal_numbers(self):
        audit(*fixture())

    def test_swapped_provenance(self):
        h, row = fixture()
        row["frames"][0]["answers"][2:4] = [row["frames"][0]["answers"][0]]*2
        with self.assertRaisesRegex(ValueError, "provenance"):
            audit(h,row)

    def test_rank_tie(self):
        h, row = fixture()
        # Duplicate is invalid even if the alternative is forged with same score.
        row["pool"]["heads"].append(deepcopy(row["pool"]["heads"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate head"):
            audit(h,row)

    def test_missing_predicate(self):
        h, row = fixture()
        row["frames"][0]["predicates"] = []
        row["frames"][0]["support"] = []
        with self.assertRaisesRegex(ValueError, "local support"):
            audit(h,row)

    def test_unspelled_number(self):
        h, row = fixture()
        row["spoken"][0] = "Alex has 124 apples."
        with self.assertRaisesRegex(ValueError, "spoken result"):
            audit(h,row)

    def test_no_selection(self):
        h,row = fixture()
        row.update(selected={"review":None}, spoken=None, gap="unresolved")
        with self.assertRaisesRegex(ValueError, "unjustified abstention"):
            audit(h,row)

    def test_extra_claim(self):
        h,row = fixture()
        row["spoken"][0] += " Or 99 apples."
        with self.assertRaisesRegex(ValueError, "spoken result"):
            audit(h,row)


if __name__ == "__main__":
    unittest.main()
