"""Recompute matched comparisons from the retained replies without model weights."""
from importlib.util import find_spec
import json
from statistics import median
import sys
import unittest
from unittest.mock import patch

from experiments import long_reference as reference

public = reference.public
if find_spec("torch"):
    with patch.object(sys, "path", [str(public.WEIGHTS.parent), *sys.path]):
        import role_chat


def report(name):
    return json.loads((public.WEIGHTS / (name+".json")).read_bytes())


class ComparisonTests(unittest.TestCase):
    def test_no_credit_for_an_intermediate_or_truncated_literal(self):
        self.assertEqual(reference.outcome("I tried 12.\nFinal: -5", False, -5), "c")
        self.assertEqual(reference.outcome("Final: -5", True, -5), "u")
        self.assertEqual(reference.outcome("**Final answer:** True.", False, 1), "w")
        self.assertEqual(reference.outcome("Final: 12\nI changed my mind.", False, 12), "u")
        self.assertEqual(reference.outcome("2 + 2 = 4", False, 4), "u")
        self.assertEqual(reference.last_literal("2 + 2 = 4"), 4)
        self.assertEqual(reference.decode("Final: Unknown."), "unknown")

    def test_public_rows_and_interactive_samples(self):
        models = [report(k) for k in ("expression_default", "role_chat", "long_reference")]
        prior = report("public_default")
        samples = []
        for i, (run, totals) in enumerate(zip(models, [(517, 81, 1152), (688, 83, 979), (501, 801, 448)])):
            self.assertEqual(set(run["tasks"]), set(public.PINS))
            combined = ""
            for task, (_, n, pin) in public.PINS.items():
                row = run["tasks"][task]
                codes = row["outcomes"]
                self.assertEqual((row["source"], len(codes)), (pin, n))
                self.assertEqual([row[k] for k in ("correct", "wrong", "unscored")],
                                 [codes.count(k) for k in "cwu"])
                combined += codes
                if i < 2:
                    self.assertEqual(len(row["elapsed_us"]), n)
                    self.assertEqual(row["provisional_events"], 0)
                    old = prior["tasks"][task]["outcomes"]
                    self.assertFalse(any(a == "c" and b != "c" for a, b in zip(old, codes, strict=True)))
                else:
                    self.assertEqual(len(row["last_outcomes"]), n)
                    self.assertEqual(row["last_hits"], row["last_outcomes"].count("c"))
                    self.assertEqual([s[0] for s in row["samples"]], list(range(0, n, 50)))
                    for idx, status, ms in row["samples"]:
                        rows = [model["tasks"][task] for model in models[:2]]
                        samples.append((status == "c" and all(r["outcomes"][idx] == "c" for r in rows),
                                        *(r["elapsed_us"][idx]/1000 for r in rows), ms))
            self.assertEqual(tuple(combined.count(k) for k in "cwu"), totals)
            if i < 2:
                self.assertTrue(all(run["retention"].values()))
                self.assertEqual(tuple(run["overall"][k] for k in ("correct", "wrong", "unscored")), totals)
        self.assertEqual(sum(r["last_hits"] for r in models[-1]["tasks"].values()), 660)
        self.assertEqual(sum(r["truncated"] for r in models[-1]["tasks"].values()), 14)
        self.assertEqual(len(samples), 35)
        self.assertEqual(sum(s[0] for s in samples), 5)
        self.assertEqual([median(s[i] for s in samples) for i in (1, 2, 3)], [7.944, 9.963, 340.8242])

    @unittest.skipUnless(find_spec("torch"), "Imports the candidate chat")
    def test_fresh_turns_include_failures(self):
        baseline = report("transfer_reference")
        self.assertEqual(baseline["files"], report("long_reference")["files"])
        for name in ("expression_default", "role_chat"):
            run = report(name)
            self.assertEqual(role_chat.paired(run["turns"]), run["conversations"])
            self.assertEqual([k for k, row in run["lists"].items() if row["false_number"]],
                             ["control-negation"])
        self.assertEqual(report("role_chat")["incorrect_events"], [["changed-unit", 0]])
        self.assertEqual(report("role_chat")["conversations"]["both"], 4)
        counts = role_chat.paired(baseline["dialogues"])
        self.assertEqual([counts[k] for k in ("both", "correct", "wrong", "unscored", "false_numbers")],
                         [1, 5, 26, 5, 5])
        self.assertEqual(role_chat.paired(baseline["dialogues"], "last")["correct"], 6)
        with self.assertRaises(ValueError):
            role_chat.paired({k: v[:-1] for k, v in baseline["dialogues"].items()})
