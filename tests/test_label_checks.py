"""Synthetic quartets and scripted votes for the ADR 0067 diagnostics."""

from importlib.util import find_spec
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request


def case(order, amount=8, *, move_selector=False):
    turns = []
    swapped = ("mip", "mip", "zog") if move_selector else ("zog", "mip", "mip")
    for left, right, selected in (("mip", "zog", "mip"), swapped):
        for x, y in (("capacity", "count"), ("count", "capacity")):
            a, b = f"{left} marks {x}.", f"{right} means {y}."
            m = f"Pia's glin shows {amount} beads for {selected}."
            turns.append(" ".join({"first": (m, a, b), "last": (a, b, m), "middle": (a, m, b)}[order]))
    return dict(tags=["mip", "zog"], people=["Pia"], name="glin", unit="beads", amount=amount, turns=turns)


def examples():
    cases = {"bo1": case("first"), "bp1": case("first", 9), "bp2": case("last", 5)}
    return {k: [request(line) for line in c["turns"]] for k, c in cases.items()}


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional label diagnostics")
class LabelChecksTests(unittest.TestCase):
    def setUp(self):
        import label_checks
        self.checks = label_checks

    def test_selector_can_precede_or_follow_both_assignments(self):
        for order in ("first", "last"):
            c = case(order)
            (facts, question), tag = self.checks.assignment(c)
            self.assertEqual(tag, order)
            self.assertEqual([f.text for f in facts], c["turns"])
            self.assertEqual([f.act for f in facts], ["assert", "contents", "contents", "assert"])
            self.assertEqual([f.amount for f in facts], [8]*4)
            self.assertEqual((question.act, question.owner, question.amount), ("ask", "pia", None))

    def test_granted_tag_control_reports_reversed_assignments_without_correcting_labels(self):
        for order in ("first", "last"):
            c = case(order)
            turns = {"bo1": [request(t) for t in c["turns"]]}
            result = self.checks.granted({"bo": [c]}, turns)
            self.assertEqual(result["order"]["counts"]["quartets"], 1)
            self.assertEqual(result["order"]["counts"]["exact"], 4)
            # Grammar cannot be verified by inspecting token order alone.
            turns["bo1"] = turns["bo1"][2:] + turns["bo1"][:2]
            self.checks.assignment(dict(c, turns=c["turns"][2:]+c["turns"][:2]))
            result = self.checks.granted({"bo": [c]}, turns)
            self.assertEqual(result["order"]["counts"]["exact"], 0)
            self.assertEqual(result["order"]["counts"]["quartets"], 0)
        t = request("Capacity mip count zog. Mip reads 4 beads.")
        self.assertEqual(self.checks.align(t, {"zog", "mip"}), ("capacity", None))
        t = request("Capacity is marked mip. Count zog. Mip reads 4 beads.")
        self.assertEqual(self.checks.align(t, {"zog", "mip"}), ("capacity", "contents"))

    def test_same_bag_and_noun_positions_are_insufficient_to_validate_a_tag_swap(self):
        extra = case("last")
        for i in (2, 3):
            extra["turns"][i] = extra["turns"][i].replace("marks", "X").replace("means", "marks").replace("X", "means")
        multiple = case("first")
        multiple["turns"] = ["Two signs. "+text for text in multiple["turns"]]
        for c in (case("middle"), case("first", move_selector=True), case("last", move_selector=True),
                  extra, multiple, dict(case("first"), tags=["mip", "mip"]),
                  dict(case("last"), tags=["zog", "mip"]), dict(case("first"), tags=["Mip", "zog"])):
            with self.subTest(case=c):
                self.checks.quartet(c)
                with self.assertRaises(ValueError):
                    self.checks.assignment(c)

    def test_prepare_requires_both_complete_groups_and_only_splits_fresh_assignments(self):
        first = [case("first", n) for n in range(1, 13)]
        last = [case("last", n) for n in range(1, 13)]
        for groups in ({"bo": first}, {"bo": first, "bp": last[:-1]}, {"bm": first, "bn": last}):
            with self.assertRaises(ValueError):
                self.checks.prepare(groups, fresh=True)
        tasks, turns, order = self.checks.prepare({"bo": first, "bp": last}, fresh=True)
        self.assertEqual(set(tasks), set(turns))
        self.assertEqual(len(turns), 24)
        self.assertEqual(order, {k: "first" if k.startswith("bo") else "last" for k in turns})
        self.assertEqual(turns["bp12"], [request(t) for t in last[-1]["turns"]])
        old = [{k: v for k, v in c.items() if k != "tags"} for c in first]
        _, turns, order = self.checks.prepare({"bm": old, "bn": old}, fresh=False)
        self.assertEqual(order, {})
        self.assertEqual(set(self.checks.slices(turns, order)), {"bm", "bn"})

    def test_bags_and_positions_cannot_resolve_opposite_assignments(self):
        controls = self.checks.controls(examples())
        for name, distinct in (("bag", 3), ("positions", 6)):
            self.assertEqual(controls[name], dict(distinct=distinct, conflicts=distinct,
                                                  best=6, total=12, possible=0))
        self.assertEqual(controls["votes"], dict(exact=6, abstained=0, false_capacity=3,
                                                noun_pairs=3, cue_pairs=0, quartets=0,
                                                bo_exact=2, bp_exact=4))

    def test_raw_recomputes_bounds_votes_and_abstentions_for_each_subset(self):
        turns = examples()
        subsets = self.checks.slices(turns, dict(bo1="first", bp1="first", bp2="last"))
        self.assertEqual(subsets, dict(bo=["bo1"], bp=["bp1", "bp2"], bo_first=["bo1"],
                                       bp_first=["bp1"], bp_last=["bp2"]))
        vocab = {"capacity": 3, "count": 4}
        correct = ["capacity", "contents", "contents", "capacity"]
        scripts = [correct*3, correct*2+[None, "capacity", "contents", "capacity"],
                   [None]*8+["report", "capacity", "deny", None]]
        nets = [SimpleNamespace(vocab=vocab, english={}, arm="repeat", classify=Mock(side_effect=v))
                for v in scripts]
        rows = self.checks.encode(turns["bo1"][0].tokens, vocab, "repeat", {})
        pool = {b"".join(pack("<4h", *row) for row in rows)}
        out = self.checks.raw(turns, nets, pool, subsets)
        # The two measurement-first cases differ only in the masked number.
        self.assertEqual(out["seen"], 2)
        self.assertEqual(out["rows"]["panel"]["bp2"], [None, "capacity", "contents", "capacity"])
        groups = out["groups"]
        self.assertEqual(set(groups), {"all", *subsets})
        self.assertEqual(groups["all"]["bound"], dict(distinct=8, conflicts=0, best=12, total=12, possible=3))
        stats = groups["all"]["stats"]
        self.assertEqual([stats[s]["exact"] for s in ("11", "23", "47", "panel")], [12, 10, 0, 10])
        self.assertEqual(stats["panel"], dict(exact=10, abstained=1, false_capacity=1, noun_pairs=5,
                                              cue_pairs=4, quartets=2, bo_exact=4, bp_exact=6))
        for key, total, exact in (("bo", 4, 4), ("bp", 8, 6), ("bp_first", 4, 4), ("bp_last", 4, 2)):
            self.assertEqual(groups[key]["bound"]["total"], total)
            self.assertEqual(groups[key]["stats"]["panel"]["exact"], exact)
        for net in nets:
            net.arm, net.classify = "baseline", Mock(return_value=None)
        baseline = self.checks.raw(turns, nets, set(), subsets)["groups"]
        self.assertEqual(baseline["all"]["bound"], dict(distinct=4, conflicts=4, best=6, total=12, possible=0))
        self.assertEqual(baseline["bp_last"]["stats"]["panel"]["abstained"], 4)

    def test_paired_chat_separates_noun_swaps_assignment_swaps_and_unsafe_writes(self):
        def item(ok, **changes):
            row = dict(unsafe=False, decision=None, exact=ok, attributed=False)
            return dict(complete=ok, row={**row, **changes}, question=dict(attributed=False))

        rows = dict(bo1=[item(True), item(True), item(False, unsafe=True, decision={}), item(False)],
                    bp1=[item(True), item(False, attributed=True), item(True), item(False, unsafe=True)],
                    bp2=[item(False), item(True), item(False), item(True)])
        rows["bo1"][3]["question"]["attributed"] = True
        with patch.object(self.checks, "chat_run", return_value=dict(rows=rows, counts=dict(quartets=0))):
            result = self.checks.paired_chat(Mock(), {})
        self.assertEqual(result["counts"], dict(quartets=0, noun_pairs=1, assignment_pairs=2,
                                                bo_complete=2, bp_complete=4, wrong_claim=1,
                                                capacity_unauthorized=1, contents_unauthorized=1,
                                                unsupported_speaker=2))
