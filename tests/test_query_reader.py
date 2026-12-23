"""Check the held-out role comparisons and guarded CPU replacement."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = patch.object(sys, "path", [str(ROOT), *sys.path])
        cls.path.start()
        cls.addClassCleanup(cls.path.stop)
        import query_score
        import portion_native
        cls.score, cls.native = query_score, portion_native
        cls.fit = query_score.chat.fit
        cls.rows = query_score.experiment.schedules()["blind"]
        cls.keys, cls.pairs = query_score.labels(cls.rows)

    def test_after_encoding_no_repeated_training_message(self):
        result = self.score.overlap(self.rows, self.keys)
        for arm in self.fit.ARMS:
            self.assertEqual(result[arm]["echoes"], [])
        self.assertEqual(result["ordered"]["distinct"], [12, 36])
        self.assertEqual(result["blind"]["distinct"], [6, 36])

    def test_training_matches_pinned_inputs_with_no_ordered_label_conflicts(self):
        data = self.score.pinned(ROOT/"results/query_fit.json", self.score.experiment.FIT)
        vocab, cases, source = self.fit.examples(self.score.query_lessons.lessons())
        self.assertEqual(source, data["training"])
        for arm in self.fit.ARMS:
            self.assertEqual(self.fit.data(vocab, cases, arm)[1], data["data"][arm])
        self.assertFalse(data["data"]["ordered"]["forced"])
        self.assertGreater(data["data"]["blind"]["forced"], 0)

    def test_reversals_and_constant_controls(self):
        self.assertEqual(len(self.pairs["questions"]), 12)
        for i, j in self.pairs["questions"]:
            self.assertEqual(self.rows[i][:2], self.rows[j][:2])
            self.assertNotEqual(self.keys[i]["answer"], self.keys[j]["answer"])
        for i, j in self.pairs["assignments"]:
            self.assertEqual(self.rows[i][2], self.rows[j][2])
            self.assertNotEqual(self.keys[i]["answer"], self.keys[j]["answer"])
        fixed = "".join(self.score.code(24, k) for k in self.keys)
        result = self.score.summarize(fixed, self.keys, self.pairs)
        self.assertEqual((result["right"], result["wrong"], result["extra"]), (12, 30, 24))
        self.assertEqual(result["pairs"], {"questions": 0, "assignments": 0})

    def test_original_locations_match_distinct_mentions(self):
        for lines, key in zip(self.rows, self.keys, strict=True):
            shares = self.score.gold(lines, key)
            self.assertEqual({s.slot for s in shares.values()}, {0, 1})
            self.assertEqual({s.turn for s in shares.values()}, {2})
        with self.assertRaises(ValueError):
            self.score.gold(["question", "3 then 3", "answer"], dict(user=3, assistant=9))

    def test_edit_must_retire_both_old_shares_and_focus(self):
        state = dict(source="a", output="b", shares={}, focus=None,
                     problem=dict(text=dict(values=[60, 4, 12]), target=1, program=["new", 0, 1, 2]))
        key = dict(source="a", output="b", total=60)
        self.assertTrue(self.score.valid_edit(dict(state=state), key))
        for stale in (dict(focus="user"), dict(shares={"assistant": dict(amount=17)})):
            self.assertFalse(self.score.valid_edit(dict(state={**state, **stale}), key))

    def test_tied_or_near_logits_retry(self):
        winner = self.native._winner
        self.assertIsNone(winner([1, 2, 2]))
        self.assertIsNone(winner([2, 2.0001, 0]))
        self.assertEqual(winner([2, 2.001, 0]), 1)

    def test_pack_rejects_wrong_layout_nonfinite_and_changed_padding(self):
        model = self.fit.Reader({"mine": 2}).eval().requires_grad_(False)
        self.assertEqual(self.native._pack(model).numel(), 21371+3*24)
        model.far.dilation = (1,)
        with self.assertRaises(ValueError):
            self.native._pack(model)
        model.far.dilation = (2,)
        model.embed.weight[0, 0] = 3
        with self.assertRaises(ValueError):
            self.native._pack(model)
        model.embed.weight[0, 0] = 0
        model.local.weight[0, 0, 0] = float("nan")
        with self.assertRaises(ValueError):
            self.native._pack(model)

    def test_native_when_built_compares_every_logit_and_retries_ties(self):
        import quantity_native as q
        if not q.BINARY.is_file() or not q.stamp().is_file() or q.stamp().read_bytes() != q.receipt():
            self.skipTest("A qualified local native build is required")
        models = tuple(self.fit.Reader({"<num>": 2}).eval().requires_grad_(False) for _ in range(3))
        for m in models:
            m.action.weight.zero_()
            m.action.bias.zero_()
        panel = self.score.chat.Panel("ordered", models)
        try:
            native = self.native.Guarded(panel, q.BINARY)
        except AttributeError:
            self.skipTest("Rebuild the optional portion scorer and requalify")
        self.assertEqual(native.qualification["retries"], 5)
        self.assertEqual(native.calls, 0)
        seq = ("<num>", "unknown")
        with patch.object(native, "_compare", wraps=native._compare) as check:
            self.assertEqual(native(seq), panel(seq))
            self.assertEqual(check.call_count, 3)
        self.assertEqual(native.retries, native.calls)
        native._call = lambda *_: self.native._Scores(status=1)
        self.assertEqual(native(seq), panel(seq))
        self.assertEqual(native.failures, 1)
