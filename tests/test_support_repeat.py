"""Retained comparisons, no checkpoints or WordNet required."""
from pathlib import Path
import json
from types import SimpleNamespace
import unittest

from experiments.owner_replay import binding_trial, support_repeat


class CommonWords(unittest.TestCase):
    def test_keep_constant_terms_and_trace_the_filter(self):
        terms = lambda *words: SimpleNamespace(terms=frozenset(words))
        rows = [terms("pencils", name) for name in ("tari", "mira")]
        self.assertEqual(support_repeat.Together()(rows, rows[0]), {"pencils", "tari"})
        gate = support_repeat.Together({"pencils"})
        self.assertEqual(gate(rows, rows[0]), {"tari"})
        self.assertEqual(gate.removed, [["pencils"]])

    def test_both_lines_required_to_support_a_conflict(self):
        lines = ["5", "7"]
        output = dict(value="conflict", attribute="now", evidence=["5"], setup_hits=0)
        def evaluate():
            return binding_trial.item(output, ("now", "conflict", [0, 1]), lines, False)
        self.assertFalse(evaluate()["sourced"])
        output["evidence"] = lines[::-1]
        self.assertTrue(evaluate()["sourced"])
        output["setup_hits"] = 1
        self.assertFalse(evaluate()["correct"])

    def test_all_registered_outcomes_and_unseen_writer(self):
        base = Path(__file__).resolve().parents[1] / "experiments/results"
        record = json.loads((base/"repeat_support.json").read_bytes())
        probe = json.loads((base/"noun_probe.json").read_bytes())
        methods = record["chat"]["methods"]
        self.assertEqual(len(methods), 13)
        self.assertEqual(record["chat"]["lexicon"]["source"], support_repeat.lexicon.SHA256)
        for method in [*methods.values(), record["reference"]]:
            entry = method["fresh"]
            total = entry["total"]
            self.assertEqual(total["correct"]+total["wrong"]+total["abstained"], 48)
            for key, quantity in total.items():
                self.assertEqual(sum(group[key] for group in entry["groups"]), quantity)
                self.assertEqual(entry["first"][key]+entry["third"][key], quantity)
            for field, score in (("scoped", "pairs"), ("values", "value_pairs"),
                                 ("sourced", "sourced_pairs")):
                trace = entry[field]
                self.assertEqual(len(trace), 48)
                self.assertEqual(sum(trace[i:i+2] == "++" for i in range(0, 48, 2)), total[score])
        raw = methods["together"]["fresh"]
        self.assertEqual(raw["total"]["pairs"], 12)
        self.assertEqual(record["reference"]["fresh"]["total"]["pairs"], 1)
        self.assertEqual(methods["dictionary"]["fresh"]["total"]["pairs"], 9)
        self.assertEqual((len(probe["restored"]), probe["gained"], probe["lost"]), (13, 4, 0))
        self.assertEqual(probe["results"]["fresh"]["digest"], raw["digest"])
