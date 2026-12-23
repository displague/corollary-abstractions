"""Test the offline vector comparison without downloads, data archives or weights."""
from hashlib import sha256
from io import BytesIO
import json
import unittest
from unittest.mock import patch

import torch

from experiments import role_vectors as v
from experiments import vector_role_trial as trial
from experiments import role_score as score


def report(name):
    return json.loads((trial.RESULTS/("vector_role_"+name+".json")).read_bytes())


class Readout(unittest.TestCase):
    def test_numbers_are_anonymous_and_keep_addresses(self):
        one = "Sam holds 7 reeds. Jo owns 19. How many more than 4?"
        two = "Sam holds 17 reeds. Jo owns 2. How many more than 2?"
        tokens, pos = v.sample(one, False)
        self.assertEqual(v.sample(two, False), (tokens, pos))
        hidden, same = v.sample(one, True)
        self.assertEqual(pos, same)
        self.assertEqual([hidden[i] for i in same], ["[MASK]"]*3)
        self.assertNotIn("more", hidden)
        self.assertEqual(tokens[:7], hidden[:7])
        bank = v.lexical(tokens, pos)
        pairs, full = v.candidates(tokens, pos, bank, False)
        self.assertEqual(pairs, [(0, 1), (0, 2), (1, 2)])
        self.assertEqual(full.shape, (3, trial.WIDTHS["lexical"]))
        self.assertTrue(torch.equal(full[0, -512:], bank[2]))
        self.assertTrue(torch.equal(full[1, -512:], bank[3]))
        self.assertIsNone(v.sample("Which 3?", False))

    def test_each_label_decodes_to_its_exact_program(self):
        for op, backwards in v.CLASSES:
            p = (op, 1, 0) if backwards else (op, 0, 1)
            logits = torch.zeros(1, 7)
            logits[0, v.label((0, 1), p)] = 1
            value, proposed = v.decode((6, 3), [(0, 1)], logits)
            self.assertEqual(proposed, p)
            self.assertEqual(value, v.Program.decode(p).execute((6, 3), v.Python))
            self.assertEqual(v.label((0, 2), p), 0)

    def test_forcing_preserves_margin_order_and_invalid_results(self):
        pairs = [(0, 1), (1, 2)]
        logits = torch.zeros(2, 7)
        logits[:, 0] = torch.tensor([10., 2.])
        logits[0, 1] = 8
        logits[1, 5] = 1
        self.assertEqual(v.decode((4, 3, 2), pairs, logits), ("missing", None))
        self.assertEqual(v.decode((4, 3, 2), pairs, logits, allow_missing=False),
                         (None, (3, 1, 2)))
        logits[0, 0] = torch.nan
        self.assertEqual(v.decode((4, 3, 2), pairs, logits, allow_missing=False), (None, None))

    def test_exclude_swapped_and_corrupt_weights(self):
        def model(w, arm="pooled"):
            buf = BytesIO()
            torch.save(dict(weights=w, arm=arm, source=v.DATA, ridge=v.RIDGE), buf)
            raw = buf.getvalue()
            row = dict(bytes=len(raw), parameters=w.numel(), sha256=sha256(raw).hexdigest())
            return row, raw
        good = torch.ones(390, 7, dtype=torch.float64)
        row, raw = model(good)
        self.assertTrue(torch.equal(trial.read("pooled", row, raw), good))
        for record, blob in ((row, raw[:-1]), model(good, "mentions"), model(good.float()),
                             model(good.reshape(7, 390)), model(good*torch.nan)):
            with self.assertRaises(ValueError):
                trial.read("pooled", record, blob)

    def test_targets_are_read_after_all_fresh_predictions(self):
        calls = []
        original = score._read

        def read(name, pin):
            self.assertEqual(len(calls), 80 if "keys" in name else 0)
            return original(name, pin)

        def infer(prompt):
            calls.append(prompt)
            return None, None

        with patch.object(score, "_read", read):
            result = score.fresh(infer, third=True)
        self.assertEqual((result["unscored"], result["pairs"]), (80, 0))
        with self.assertRaises(ValueError):
            score.fresh(infer, third=True, second=True)

    def test_all_scores_use_the_frozen_inputs(self):
        raw = (trial.RESULTS/"vector_role_training.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(raw).hexdigest(), trial.PIN)
        trained = json.loads(raw)
        base, forced = report("scores"), report("forced")
        self.assertEqual(set(trained["weights"]), set(v.ARMS))
        self.assertEqual(base["encoder"], trained["encoder"])
        self.assertEqual((base["pin"], base["torch"], base["threads"]), (trial.PIN, trained["torch"], 1))
        self.assertEqual(trained["source"], v.DATA)
        for name in ("encoder", "torch", "threads", "pin", "blind", "keys"):
            self.assertEqual(base[name], forced[name])
        for entry in (base, report("reference"), report("controls")):
            self.assertEqual((entry["blind"], entry["keys"]), (score.THIRD, score.THIRD_KEYS))
        for evidence in report("controls")["audit"].values():
            self.assertEqual((evidence["direct"], evidence["retained"]), (0, 7204))
        for arm in v.ARMS:
            for group in ("first", "second", "fresh", "public"):
                a = base["methods"][arm][group]
                b = forced["methods"][arm][group]
                self.assertEqual(a["total"], 1000 if group == "public" else 80)
                self.assertEqual(b["total"], a["total"])
                self.assertEqual(b["missing"], 0)
                self.assertEqual(a["missing"], b["numbers"]-a["numbers"]+
                                 b["unscored"]-a["unscored"])
                self.assertGreaterEqual(b["wrong_numbers"], a["wrong_numbers"])
