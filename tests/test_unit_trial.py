"""Question and unit assignments are read only for scoring."""
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "experiments"
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from unit_blind import CASES
    from unit_oracle import PAIRS, UNITS, FRAMES
    if find_spec("torch"):
        import unit_trial


def evidence():
    return json.loads((ROOT/"results/unit_trial.json").read_bytes())


class UnitHoldoutTests(unittest.TestCase):
    def test_same_transfers_new_object(self):
        self.assertEqual(sha256(json.dumps(CASES).encode()).hexdigest(), evidence()["cases"])
        self.assertEqual(len(CASES), 28)
        self.assertEqual(len(PAIRS), 12)
        self.assertEqual({k for pair in PAIRS for k in pair}, set(UNITS))
        data = {key: (turns, gold) for key, turns, gold in CASES}
        self.assertEqual(len(data), len(CASES))
        self.assertEqual(sum(len(t) for t, _ in data.values()), 108)
        for key, other in PAIRS:
            turns, gold = data[key]
            contrast, missing = data[other]
            self.assertEqual(turns[:-2], contrast[:-1])
            self.assertEqual(gold[0], -gold[1])
            self.assertEqual(missing, (None,))
            words = [re.findall(r"[A-Za-z]+|[0-9]+", raw) for raw in turns]
            ledger = {}
            objects = set()
            for tokens, frame in zip(words, FRAMES[key], strict=True):
                kind, giver, recipient, amount, obj, _ = frame
                if kind == 1:
                    objects.add(tokens[obj].lower())
                    for who, sign in [(giver, -1), (recipient, 1)]:
                        person = tokens[who]
                        ledger[person] = ledger.get(person, 0) + sign*int(tokens[amount])
            unit, = objects
            for i, expected in enumerate(gold, -2):
                self.assertEqual(ledger[words[i][FRAMES[key][i][-1]]], expected)
                mention = words[i][UNITS[key][i]].lower()
                self.assertIn(mention, [unit, unit.removesuffix("s"), unit.removesuffix("es")])
            changed = re.findall(r"[A-Za-z]+|[0-9]+", contrast[-1])[UNITS[other][0]].lower()
            self.assertNotIn(changed, [unit, unit.removesuffix("s"), unit.removesuffix("es")])

    @unittest.skipUnless(find_spec("torch"), "Torch needed for replay scoring imports")
    def test_counts_and_reference(self):
        record = evidence()
        baseline = json.loads((ROOT/"results/unit_reference.json").read_bytes())
        self.assertEqual(baseline["cases"], record["cases"])
        self.assertEqual(record["reference"], unit_trial.score(baseline["dialogues"]))
        for name, run in record["runs"].items():
            self.assertEqual(set(run["values"]), set(unit_trial.DATA))
            for k, v in unit_trial.counts(run["values"]).items():
                self.assertEqual(v, run["counts"][k], (name, k))
            if "pointers" in run:
                guesses = run["pointers"]["guesses"]
                hits = sum(x == y for k, labels in UNITS.items()
                           for x, y in zip(labels, guesses[k], strict=True))
                self.assertEqual(hits, run["pointers"]["exact"])
        self.assertEqual(record["runs"]["ungated"]["supplied"]["both"], 12)
        self.assertEqual(record["runs"]["strict"]["counts"]["contrasts"], 0)
        self.assertEqual(record["runs"]["mention_regular"]["counts"]["contrasts"], 2)
        self.assertEqual(record["runs"]["mention_regular"]["supplied"]["contrasts"], 12)
        self.assertFalse(any(run["incorrect_proposals"] for run in record["runs"].values()))
        self.assertEqual(record["runs"]["strict"]["values"]["control-stock"], ["29"])
