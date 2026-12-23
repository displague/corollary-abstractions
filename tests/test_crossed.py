"""A safe silence can never earn explicit missing credit."""
from pathlib import Path
import json
import unittest

from experiments.owner_replay import crossed


def response(value, evidence=(), *, setup=0):
    return dict(value=value, spoken=str(value), evidence=evidence, setup_hits=setup,
                ns=100, attribute="now")


class SwapTests(unittest.TestCase):
    def pair(self, a, b):
        return crossed.score([a, b], [dict(id=1, lines=["I counted 0."])],
                             [dict(id=1, attribute="now", present=[0, 0], absent=[None, None])],
                             False)["total"]

    def test_answering_one_and_declining_the_other_is_partial(self):
        self.assertEqual(self.pair(response(None), response(None))["source_safe"], 0)
        zero = response(0, ("I counted 0.",))
        safe = self.pair(zero, response(None))
        self.assertEqual((safe["source_safe"], safe["source_pairs"]), (1, 0))
        self.assertEqual(self.pair(zero, response("missing"))["source_pairs"], 1)
        self.assertEqual(self.pair(zero, response(0))["false_number"], 1)

    def test_missing_source_and_premature_answer_cannot_pass(self):
        self.assertEqual(self.pair(response(0), response("missing"))["source_pairs"], 0)
        self.assertEqual(self.pair(response(0, ("I counted 0.",), setup=1),
                                   response("missing"))["pairs"], 0)

    def test_replay_and_script_contract(self):
        rows = crossed.read("crossed_blind.json", crossed.HISTORY)
        keys = crossed.read("crossed_keys.json", crossed.KEY)
        self.assertEqual(len(rows), len(keys))
        with self.assertRaises(ValueError):
            crossed.read("crossed_keys.json", "x")
        results = Path(__file__).parents[1]/"experiments/results/crossed.json"
        data = json.loads(results.read_bytes())
        entries = data["chat"] | {"reference": data["reference"]["scores"]}
        self.assertEqual(len(entries), 15)
        for v in entries.values():
            self.assertEqual(v["total"]["present"] + v["total"]["missing"]
                             + v["total"]["wrong"] + v["total"]["abstained"], 48)
            for metric, value in v["total"].items():
                self.assertEqual(v["owner"][metric]+v["item"][metric], value)
                self.assertEqual(v["now"][metric]+v["limit"][metric], value)
            self.assertEqual(v["total"]["pairs"], 0)
        self.assertEqual(entries["sparse"]["total"]["false_number"], 5)
        self.assertEqual(entries["reference"]["total"]["false_number"], 24)
        self.assertEqual(entries["words-47"]["regressions"], dict(relay_first=[3], relay_second=[3]))
        self.assertEqual(entries["strict"]["total"]["sourced"], 2)
        self.assertEqual(entries["strict"]["regressions"], {})
