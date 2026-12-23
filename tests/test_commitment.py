"""Keep the blinded comparisons independent of installed checkpoints."""
from hashlib import sha256
from io import BytesIO
import json
import unittest

import torch

from experiments.owner_replay import commitment as fit, commitment_trial as trial
from experiments.owner_replay import endorsement_trial as original


def result(name):
    return json.loads((trial.RESULTS/(name+".json")).read_bytes())


class Learning(unittest.TestCase):
    def test_only_opened_examples_are_fit(self):
        self.assertEqual(set(fit.OPENED), set(original.PINS))
        for name in fit.OPENED:
            self.assertEqual(len(fit.pairs(name)), 24)
        with self.assertRaises(ValueError):
            fit.pairs("detour")
        self.assertEqual(fit.mask("Jo owns 25 cases."), fit.mask("Jo owns 7 cases."))
        self.assertIsNone(fit.mask("Jo put 7 shells in 3 jars."))
        self.assertIsNone(fit.mask("A jar of shells."))

    def test_paired_fit_changes_sign_when_both_names_change_sides(self):
        x = torch.eye(6, dtype=torch.float64)
        for arm in fit.ARMS:
            w, b = fit.coefficients(x, arm)
            v, c = fit.coefficients(x[[1, 0, 3, 2, 5, 4]], arm)
            torch.testing.assert_close(w, -v)
            torch.testing.assert_close(b, -c)
            labels = (x @ w+b > 0)[::2]
            self.assertEqual(int(labels.sum()), 2 if arm == "scrambled" else 3)
        with self.assertRaises(ValueError):
            fit.coefficients(x[:3], "difference")

    def test_word_reader_is_independent_and_rejects_forged_payloads(self):
        key = "both-words-ordinary"
        buf = BytesIO()
        torch.save(dict(key=key, version=fit.FORMAT, source=original.PINS,
                        vocab=["jar", "vase"], w=torch.tensor([1., -1.], dtype=torch.float64),
                        b=torch.tensor(0., dtype=torch.float64), ridge=fit.RIDGE, encoder=None), buf)
        raw = buf.getvalue()
        receipt = dict(parameters=3, bytes=len(raw), sha256=sha256(raw).hexdigest())
        model = fit.Predictor(raw, key, receipt, None)
        self.assertIs(model("1 jar"), True)
        self.assertIs(model("1 vase"), False)
        self.assertIsNone(model("one vase"))
        for invalid, blob in [(key, raw[:-1]), ("both-words-difference", raw)]:
            with self.assertRaises(ValueError):
                fit.Predictor(blob, invalid, receipt, None)

    def test_ledger_and_classification_populations(self):
        raw = (trial.RESULTS/"commitment_fit.json").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(raw).hexdigest(), trial.PIN)
        weights = json.loads(raw)["weights"]
        self.assertEqual(len({entry["sha256"] for entry in weights.values()}), 27)
        report = result("commitment_chat")
        self.assertEqual(report["manifest"], trial.PIN)
        self.assertEqual(report["audit"], json.loads(json.dumps(trial.audit())))
        self.assertFalse(any(trial.audit()["overlap"].values()))
        self.assertEqual(set(report["methods"]), set(weights) | {"default", "accept", "length", "panel"})
        for name, data in report["methods"].items():
            source = name.split("-")[0]
            if source in fit.OPENED:
                self.assertEqual(set(fit.OPENED)-{source}, {data["cohort"]})
            else:
                self.assertEqual(data["cohort"], "detour")
            scored = data["outcome"]
            self.assertEqual(len(scored["codes"]), 48)
            self.assertEqual(scored["codes"].count("+"), scored["total"]["correct"])
            self.assertEqual(sum(g["pairs"] for g in scored["groups"]), scored["total"]["pairs"])
        self.assertEqual(result("commitment_reference")["prompt"], original.PROMPT)
        self.assertEqual(result("commitment_public")["overall"]["total"], 1750)
