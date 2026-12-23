"""Route auditor mutation tests using synthetic histories and evidence only."""
from copy import deepcopy
import unittest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from route_checks import audit_routes


def fixture(left, right, convert=True):
    h = ["Each box has 4 pens", f"Red has 2 {left}", f"Blue has 3 {right}",
         "Alice took red", "Bob took blue", "How many pens did Alice get?", ""]
    def span(turn, word):
        start = h[turn].index(word)
        return [turn, start, start + len(word)]
    heads = [{"number": span(t, n), "word": span(t, noun), "score": 1.0}
             for t, n, noun in ((0, "4", "pens"), (1, "2", left), (2, "3", right))]
    base = span(0, "box")
    via = [u != "pens" for u in (left, right)]
    morph = [{"source": i, "base": base, "selected": True,
              "exact": [12, 34], "related": []} for i, u in enumerate((left, right), 1)
             if u == "boxes"]
    path = dict(heads=[1, 2], unit=span(5, "pens"), rate=0 if any(via) else None,
                base=base if any(via) else None, via=via, score=3.0, linked=True,
                witnesses=[x for m in morph for x in m["exact"]])
    rates = [base, base, heads[0]["number"], heads[0]["word"]] if any(via) else [None]*4
    sources = [span(5, "Alice"), path["unit"], *rates,
               heads[1]["number"], heads[1]["word"], heads[2]["number"], heads[2]["word"],
               span(3, "Alice"), span(4, "Bob")]
    return h, {"pool": {"heads": heads, "morphology": morph, "incomplete": False},
               "routes": {"paths": [path], "incomplete": False, "top": 0, "selected": 0},
               "frames": [{"sources": sources, "line": 0}]}


class RouteChecks(unittest.TestCase):
    def test_valid_shapes(self):
        for left, right in (("boxes", "pens"), ("pens", "boxes"),
                            ("boxes", "boxes"), ("box", "boxes"), ("pens", "pens")):
            with self.subTest(left=left, right=right):
                audit_routes(*fixture(left, right))

    def test_corrupt_paths(self):
        h, row = fixture("boxes", "boxes")
        for key, replacement in (("via", [True, False]), ("heads", [1, 1]),
                                 ("witnesses", [12, 34]), ("score", 4),
                                 ("unit", [5, 0, 3]), ("base", [0, 0, 4]),
                                 ("rate", 2)):
            with self.subTest(key=key):
                changed = deepcopy(row)
                changed["routes"]["paths"][0][key] = replacement
                with self.assertRaises(ValueError):
                    audit_routes(h, changed)

    def test_frame_corruptions(self):
        h, row = fixture("boxes", "pens")
        for idx in (1, 2, 3, 4, 5, 6, 7, 8, 9):
            changed = deepcopy(row)
            changed["frames"][0]["sources"][idx] = None
            with self.assertRaises(ValueError):
                audit_routes(h, changed)
        h, row = fixture("pens", "pens")
        row["frames"][0]["sources"][3] = [0, 5, 8]
        with self.assertRaises(ValueError):
            audit_routes(h, row)

    def test_selection_and_limits(self):
        h, row = fixture("boxes", "pens")
        for key, value in (("top", None), ("selected", -1), ("initial", None),
                           ("incomplete", True)):
            changed = deepcopy(row)
            changed["routes"][key] = value
            with self.assertRaises(ValueError):
                audit_routes(h, changed)
        row["routes"].update(incomplete=True, top=None, selected=None)
        row["frames"] = []
        audit_routes(h, row)

    def test_tied_route_review(self):
        h, row = fixture("box", "box")
        h[0] += " box"
        graph = row["routes"]
        second = deepcopy(graph["paths"][0])
        second["base"] = [0, len(h[0])-3, len(h[0])]
        graph["paths"].append(second)
        graph.update(top=None, initial=None, selected=0, review={"ties": [0, 1]})
        audit_routes(h, row)
        graph["review"]["ties"] = [0]
        with self.assertRaises(ValueError):
            audit_routes(h, row)

    def test_linked_rank(self):
        h, row = fixture("boxes", "pens")
        row["routes"]["paths"][0]["linked"] = False
        row["routes"]["selected"] = None
        row["frames"] = []
        audit_routes(h, row)


if __name__ == "__main__":
    unittest.main()
