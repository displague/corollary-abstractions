"""Audit the retained inventory comparisons without models, prompts or answer keys."""
import json
from pathlib import Path
import unittest


RESULTS = Path(__file__).resolve().parents[1] / "experiments/results"
SEEDS = (11, 23, 47)
FITS = {f"{arm}-{seed}" for arm in ("words", "shape") for seed in SEEDS}
METHODS = FITS | {"default", "previous", "sparse"} | {f"hybrid-{s}" for s in SEEDS}


def pairs(hits):
    return {i // 2 for i in range(0, len(hits), 2) if hits[i:i + 2] == "++"}


class InventoryResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((RESULTS / "inventory_properties.json").read_bytes())
        cls.chat = data["chat"]
        cls.methods = cls.chat["methods"]
        cls.strict = data["reference"]
        cls.reasoned = data["reasoned"]

    def check_trace(self, run, n, reference=False):
        self.assertIs(run["reference"], reference)
        self.assertEqual(run["timing"]["requests"], n)
        self.assertGreater(run["timing"]["median_ms"], 0)
        self.assertEqual(run["total"]["total"], n)
        self.assertEqual(len(run["groups"]), 3)
        self.assertEqual([g["missing"] for g in run["groups"]], [n//6, n//6, 0])
        self.assertEqual(run["total"]["unsupported"], 0)
        self.assertEqual(run["total"]["intercepted"], 0)
        self.assertEqual(run["total"]["cut"], 0)
        for field, count in run["total"].items():
            self.assertEqual(sum(g[field] for g in run["groups"]), count)
            self.assertEqual(run["limit"][field] + run["now"][field], count)
        for category, sl in (("limit", slice(None, None, 2)), ("now", slice(1, None, 2))):
            self.check_counts(run[category], run["hits"][sl], run["numeric_hits"][sl], reference)
        self.check_counts(run["total"], run["hits"], run["numeric_hits"], reference)
        for i, group in enumerate(run["groups"]):
            sl = slice(i * (n//3), (i + 1) * (n//3))
            self.check_counts(group, run["hits"][sl], run["numeric_hits"][sl], reference)
        for key, metric in (("hits", "pairs"), ("numeric_hits", "numeric_pairs")):
            self.assertEqual(len(pairs(run[key])), run[metric])
            self.assertEqual(sum(g[metric] for g in run["groups"]), run[metric])
        setup = 0 if reference else {24: 126, 48: 276}[n]
        self.assertEqual(run["setup"], dict(lines=setup, fallbacks=setup, setup_hits=0, setup_digits=0))

    def check_counts(self, row, actions, values, reference):
        for trace, correct, wrong in ((actions, "correct", "wrong"), (values, "numeric", "wrong_value")):
            self.assertEqual(len(trace), row["total"])
            self.assertLessEqual(set(trace), set("+-x"))
            self.assertEqual(trace.count("+"), row[correct])
            self.assertEqual(trace.count("x"), row[wrong])
            self.assertEqual(trace.count("-"), row["abstained"])
            self.assertEqual(row[correct] + row[wrong], row["issued"])
        self.assertLessEqual(set(zip(actions, values)), {("+", "+"), ("-", "-"), ("x", "+"), ("x", "x")})
        self.assertLessEqual(row["bad_number"], row["wrong"])
        self.assertLessEqual(row["numeric"] - row["correct"], row["wrong_scope"])
        self.assertLessEqual(row["wrong_scope"], row["wrong"])
        self.assertLessEqual(row["correct"] - row["right_number"], row["missing"])
        self.assertGreaterEqual(row["correct"] - row["right_number"], 0)
        self.assertEqual(row["checked"], 0 if reference else row["right_number"])
        if "pairs" in row:
            self.assertEqual(len(pairs(actions)), row["pairs"])
            self.assertEqual(len(pairs(values)), row["numeric_pairs"])

    def test_every_method_and_both_histories(self):
        self.assertEqual(set(self.methods), METHODS)
        for name, method in self.methods.items():
            with self.subTest(name=name):
                self.check_trace(method["fresh"], 48)
                self.check_trace(method["opened"], 24)
                for key in ("fresh", "opened"):
                    self.assertEqual(method[key]["pins"], self.methods["default"][key]["pins"])
        for arm in (self.strict, self.reasoned):
            self.check_trace(arm["fresh"], 48, reference=True)
            self.assertEqual(arm["fresh"]["pins"], self.methods["default"]["fresh"]["pins"])

    def test_predictions_and_disjoint_successes(self):
        reference = self.strict["fresh"]
        wins = pairs(reference["numeric_hits"])
        self.assertEqual(len(wins), 3)
        self.assertEqual([g["numeric_pairs"] for g in reference["groups"]], [0, 0, 3])
        self.assertEqual(reference["groups"][2]["numeric"], 9)
        for seed in SEEDS:
            word = self.methods[f"words-{seed}"]["fresh"]
            shape = self.methods[f"shape-{seed}"]["fresh"]
            self.assertGreater(word["pairs"], shape["pairs"])
            self.assertGreater(word["groups"][2]["pairs"], 0)
            self.assertGreater(word["total"]["correct"], 16)
            self.assertGreater(word["numeric_pairs"], len(wins))
            self.assertFalse(wins & pairs(word["numeric_hits"]))
            self.assertLess(word["groups"][2]["numeric"], reference["groups"][2]["numeric"])
            self.assertLess(2 * word["timing"]["median_ms"], reference["timing"]["median_ms"])
        sparse = pairs(self.methods["sparse"]["fresh"]["hits"])
        hybrid = pairs(self.methods["hybrid-23"]["fresh"]["hits"])
        self.assertEqual((len(sparse), len(sparse - hybrid), len(hybrid - sparse)), (13, 1, 1))

    def test_weak_reference_and_format_failures(self):
        self.assertEqual(self.strict["files"], self.reasoned["files"])
        self.assertEqual(self.strict["system"], self.reasoned["system"])
        self.assertNotEqual(self.strict["prompt"], self.reasoned["prompt"])
        strict = self.strict["fresh"]["total"]
        self.assertEqual(strict["right_number"] + strict["bad_number"], 48)
        self.assertLess(strict["numeric"], strict["missing"])
        sensitivity = self.reasoned["fresh"]["total"]
        self.assertEqual(self.reasoned["format_failures"], 35)
        self.assertEqual(sensitivity["abstained"], self.reasoned["format_failures"])
        self.assertEqual(sensitivity["numeric"], 4)

    def test_retention_and_prior_comparison(self):
        earlier = json.loads((RESULTS / "session_chat.json").read_bytes())["modes"]
        for new, old in (("default", "default"), ("previous", "gated")):
            self.assertEqual(self.methods[new]["retained"], earlier[old]["retained"])
            for key in ("hits", "pairs", "digest"):
                self.assertEqual(self.methods[new]["opened"][key], earlier[old]["fresh"][key])
        baseline = self.methods["default"]["retained"]
        self.assertEqual(sum(baseline["correct"].values()), 517)
        changed = {"words-47": 2, "hybrid-47": 2, "sparse": 1}
        for name, method in self.methods.items():
            retained = method["retained"]
            self.assertEqual(retained["public_sha"], baseline["public_sha"])
            self.assertEqual(retained["correct"], baseline["correct"])
            self.assertEqual(retained["dialogs_sha"] != baseline["dialogs_sha"], name in changed)
            if name != "default":
                self.assertEqual(retained["changes"], dict(public=0, dialogs=changed.get(name, 0)))

    def test_six_frozen_fits_and_native_agreement(self):
        manifest = json.loads((RESULTS / "inventory_property_training.json").read_bytes())
        self.assertEqual(manifest["source"], self.chat["sparse"]["source_sha256"])
        self.assertEqual(set(manifest["checkpoints"]), FITS)
        self.assertEqual(set(self.chat["calls"]), FITS)
        self.assertEqual(set(self.chat["fresh_parity"]), FITS)
        self.assertEqual(sum(v["calls"] for v in self.chat["calls"].values()), 5715)
        for name, calls in self.chat["calls"].items():
            self.assertEqual(manifest["checkpoints"][name]["parameters"], 9545)
            self.assertEqual(calls["retries"], 0)
            for run, n, skipped in ((calls["qualification"], 36, 2), (self.chat["fresh_parity"][name], 186, 0)):
                self.assertEqual((run["inputs"], run["skipped"], run["calls"]), (n, skipped, n - skipped))
                self.assertEqual(run["retries"], 0)
                self.assertEqual(run["mask_mismatches"], 0)
                for kind in ("intent", "pointer"):
                    self.assertLessEqual(run[f"max_{kind}_error"], 1e-4)
                    for backend in ("guarded", "raw"):
                        self.assertEqual(run[f"{backend}_{kind}_mismatches"], 0)
