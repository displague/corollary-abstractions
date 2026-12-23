"""Guard the sealed quantity contrasts, addresses and whole-session controls."""
from collections import Counter
from importlib.util import find_spec
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def report(stem):
    return json.loads((ROOT/"results"/f"binding_{stem}.json").read_bytes())


class RetainedTests(unittest.TestCase):
    def test_gate_interventions_preserve_the_first_reply_and_source_only_denominators(self):
        methods = report("gate")["methods"]
        self.assertEqual(len({v["public"]["initial"] for v in methods.values()}), 1)
        for row in methods.values():
            public = row["public"]
            self.assertEqual(sum(public["prior"].values()), public["first_numbers"])
            self.assertEqual(sum(public["stages"].values()), 1000)
            self.assertEqual(sum(sum(v["stages"].values()) for v in row["writers"].values()), 216)
        checked = report("public")["methods"]["full"]["selection"]["multiple"]
        pairs = methods["full-ordered"]["public"]["selected"]
        self.assertEqual(sum(pairs.values()), checked["admitted"])
        self.assertEqual(pairs["both"]+pairs["reader"], checked["correct"])

    def test_supported_and_unsupported_requests_are_both_counted(self):
        g = report("grade")
        self.assertEqual(g["interventions"], 48)
        self.assertEqual(set(g["split"]), set(g["removed"]))
        for row in (*g["split"].values(), g["shared"], g["numeric"], g["wait"]):
            self.assertFalse(row["different_prefixes"])
            for field, early in (("strict", "strict_prior_numbers"), ("reviewed", "prior_numbers")):
                mark = row[field]
                self.assertEqual(len(mark["codes"]), 48)
                self.assertEqual(mark["right"]+mark["wrong"]+mark["unscored"], 40)
                self.assertEqual(mark["coverage"], mark["right"]+mark["wrong"]+len(mark["unsupported"]))
                self.assertEqual(mark["confirmed_pairs"], [
                    j for j in mark["pairs"] if all(mark["codes"][i-1] == "+" or i in mark["explicit"]
                                                     for i in (2*j-1, 2*j))])
                spoiled = {(i+1)//2 for i, _ in row[early]}
                self.assertEqual(mark["quiet_pairs"], [j for j in mark["confirmed_pairs"] if j not in spoiled])
            if "selection" in row:
                stages = row["selection"]["stages"]
                self.assertEqual(sum(stages.values()), 48)
                self.assertEqual(stages["executed"], len(row["evidence"]["selected"]))
                self.assertLessEqual(set(row["evidence"]["exact"]), set(row["selection"]["matched"]))
        for row in g["removed"].values():
            self.assertEqual(row["reviewed"]["coverage"], 0)
        for mode in ("split", "removed"):
            self.assertEqual(dict(g[mode]["full"], timing=None), dict(g[mode]["typed"], timing=None))

    def test_nonconstant_panels_and_complete_sessions(self):
        r = report("measure")
        self.assertEqual(r["fits"], report("grade")["fits"])
        for panel in r["panels"].values():
            self.assertEqual(sum(panel["choices"].values()), panel["cases"])
            self.assertGreaterEqual(len(panel["choices"].keys()-{"None"}), 2)
            proposals = sum(int(size)*count for size, count in panel["sizes"].items())
            self.assertEqual(panel["calls"], proposals*len(panel["rounds"]))
            self.assertLessEqual(max(panel["drift"]), 1e-4)
            self.assertTrue(0 <= panel["retries"] <= panel["recomputed"] < panel["calls"])
        self.assertEqual(len(r["rounds"]), 6)
        for row in r["rounds"]:
            self.assertEqual([row[k]["requests"] for k in ("full", "typed")], [48, 48])

    def test_single_turn_and_script_answers_are_retained(self):
        replay = report("replay")
        self.assertEqual(replay["opened"]["full"], replay["opened"]["typed"])
        original = json.loads((ROOT/"results"/"typed_replay.json").read_bytes())["runs"]["words"]
        for name, run in replay["broader"].items():
            self.assertFalse(replay["scripts"][name]["changed"])
            row = run["public"]
            self.assertEqual(row["traces"], original["traces"])
            self.assertEqual(row["report"]["overall"]["candidate"]["outputs_sha256"],
                             original["report"]["overall"]["candidate"]["outputs_sha256"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class BindingScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import binding_score
        cls.g = binding_score
        cls.histories = cls.g.capture.histories()
        cls.keys = cls.g.old.pinned("binding_keys.json", cls.g.KEY)

    def test_authored_contrasts_and_seals(self):
        g = self.g
        labels = g.labels(self.histories, self.keys)
        self.assertEqual(Counter(k["op"] for k in labels),
                         dict(add=10, subtract=10, multiply=10, divide=10, none=8))
        grade = report("grade")
        no_alternative = [i for i, k in enumerate(labels, 1) if k["alternatives"] == 0]
        self.assertEqual(no_alternative, grade["no_alternative"])
        self.assertEqual(set(grade["split"]), set(g.capture.READERS))
        self.assertEqual([grade[k] for k in ("inputs", "ordered", "supplement", "keys", "review", "fits")],
                         [g.capture.INPUT, g.ORDERED, g.SUPPLEMENT, g.KEY, g.REVIEW, g.PIN])
        tags = g.old.pinned("binding_review.json", g.REVIEW)
        self.assertEqual(len(tags), len({t["id"] for t in tags}))
        self.assertEqual(len(tags), grade["distinct"])
        for row in (*grade["split"].values(), grade["shared"], grade["numeric"], grade["wait"]):
            self.assertEqual(g.breakdown(row), row["by_group"])

    def test_spelling_control_sees_visible_digits_and_ties_go_to_earlier_positions(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import binding_gate as gate
        words = "3 red apples 7 pink plums 10 green pears".split()
        self.assertEqual(gate.overlap(words, ["unknown"]), [0, 1])
        self.assertEqual(gate.overlap(words, ["3", "10"]), [0, 2])
        # Two weaker matches can outweigh one adjacent match.
        self.assertEqual(gate.overlap(words, ["red", "10"]), [1, 2])
        self.assertEqual(gate.overlap(words, ["pink", "green"]), [1, 2])
        with self.assertRaises(ValueError):
            gate.overlap(["5"], ["5"])

    def test_keys_require_an_independent_valid_program_for_each_supported_request(self):
        for i, change in [(0, dict(source=False)), (0, dict(source=1)), (0, dict(slots=[0, 0])),
                          (0, dict(slots=[0, True])), (0, dict(slots=[0, 3])), (0, dict(value=60)),
                          (1, dict(op="subtract", slots=[0, 2], value=18)), (33, dict(value=0)),
                          (33, dict(slots=[0, 2])), (33, dict(source=0, op="add", slots=[0, 1], value=58))]:
            keys = list(self.keys)
            keys[i] = dict(keys[i], **change)
            with self.subTest(row=i, change=change), self.assertRaises(ValueError):
                self.g.labels(self.histories, keys)
        for source, message in (("Extra. "+self.histories[0][0], "contrast"), ("34, 27, 34.", "Ambiguous")):
            with self.assertRaisesRegex(ValueError, message):
                self.g.labels([[source, *self.histories[0][1:]], *self.histories[1:]], self.keys)

    def test_a_selector_can_identify_an_excluded_quantity_but_must_occur_in_the_source(self):
        g = self.g
        label = g.labels(self.histories, self.keys)[16]
        source = self.histories[16][label["source"]]
        values = g.grade.amounts(source)
        selector, = g.grade.amounts(self.histories[16][-1])
        self.assertNotIn(values.index(selector), label["slots"])
        for i, question in ((16, "Which other runners?"), (16, "What about 99?"),
                            (16, "The 23 or 31?"), (0, "The 34?")):
            histories = list(self.histories)
            histories[i] = [*histories[i][:-1], question]
            with self.subTest(question=question), self.assertRaisesRegex(ValueError, "selector|echo"):
                g.labels(histories, self.keys)

    def test_ranking_survives_missing_vote_but_execution_must_bind_the_same_addresses(self):
        history = ["The counts were 4, 5 and 20.", "How many times larger is the last than the first?"]
        key = dict(source=0, slots=[2, 0])
        step = dict(distance=1, stage="program", allowed=True, pair=[0, 2], pairs=3, choice=[3, 2, 0])
        trace = dict(distance=1, op="divide", slots=[2, 0], total=5)

        def score(event, proof):
            return self.g.proposals([dict(decisions=[event], traces=[proof])], [history], [key])

        self.assertEqual(score(step, trace), dict(stages=dict(executed=1), matched=[1]))
        missing = dict(step, stage="no program", outcome="missing", choice=None)
        self.assertEqual(score(missing, None), dict(stages=dict(missing=1), matched=[1]))
        self.assertEqual(score(dict(allowed=False), None), dict(stages=dict(rejected=1), matched=[]))
        for change in (dict(pair=[0, 1]), dict(pair=[2, 0]), dict(pair=[0, 3]), dict(pairs=6)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                score(dict(step, **change), trace)
        for proof in (None, dict(trace, slots=[0, 2]), dict(trace, total=4), dict(trace, op="subtract")):
            with self.subTest(proof=proof), self.assertRaises(ValueError):
                score(step, proof)

    def test_no_memory_falls_back_to_the_standalone_proposal(self):
        reader = self.g.capture.reader
        plan = SimpleNamespace(op="add", slots=(0, 1), value=7, basis="")
        base = SimpleNamespace(arm="words", decisions=lambda words: [(True, [0]*len(words))]*3,
                               arithmetic=lambda text: plan)
        original = SimpleNamespace(name="overlap", base=base)
        attempt = reader.Attempt(reader.Policy("full", original, None), "turn")
        self.assertEqual(attempt.reply("I have 3 pears and 4 apples. How many fruits?")[0], "7")
        self.assertFalse(attempt.trace["prior"])
        self.assertIsNone(attempt.decision)

    def test_pooled_counters_count_every_proposal_and_exclude_typed(self):
        g = self.g
        rows = {name: [dict(decisions=[None, dict(pairs=3)])] for name in g.capture.READERS}
        totals = {arm: [15 if arm == "full" else 3, 0, 0, 0] for arm in g.fit.ARMS}
        data = dict(panel_totals=totals, runs=dict(split=rows))
        g.counters(data)
        for bad in ([3, 0, 0, 0], [18, 0, 0, 0], [15, 1, 0, 0],
                    [15, 0, 15, 0], [15, 0, 0, 5], [15, False, 0, 0]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "counters"):
                g.counters(dict(data, panel_totals=dict(totals, full=bad)))
