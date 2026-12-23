"""Pure grading and denominator checks. No checkpoints, archives or GPU."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments import turn_public as study


class PublicHistoryTests(unittest.TestCase):
    def setUp(self):
        self.pair = ["I picked 6 pears and 12 plums.", "How many pieces of fruit?"]
        self.row = dict(input=study.history.digest(self.pair), replies=["Noted", "Final: 18"],
                        ns=10_000_000, turn_ns=[1_000_000, 9_000_000], cuts=[False, False])
        model = study.qwen
        self.record = dict(system=dict(revision=model.REV, mode="greedy", dtype="float16", cap=model.CAP,
                                       device="mock", torch="A", python="B", transformers="C"),
                           instruction=model.NUMERIC, files={"model.safetensors": model.FILE},
                           records=[self.row], setup_ns=123, gpu_peak_allocated=100)

    def test_trimming_keeps_all_thousand_targets_and_checks_source_pin(self):
        body = [{"Body": " "+self.pair[0], "Question": self.pair[1]+" ", "Answer": 18}]*1000
        raw = json.dumps(body).encode()
        pin = ("mock", 1000, sha256(raw).hexdigest())
        with patch.dict(study.public.PINS, SVAMP=pin), patch.object(Path, "read_bytes", return_value=raw):
            pairs, labels, _ = study.schedule()
            self.assertEqual(pairs, [self.pair]*1000)
            self.assertEqual(labels, [Fraction(18)]*1000)
            for joined in ([("different", Fraction(18))]*1000, [(" ".join(self.pair), Fraction(18))]*999):
                with patch.object(study.public, "cases", return_value=joined), self.assertRaises(ValueError):
                    study.schedule()
            with patch.object(Path, "read_bytes", side_effect=[raw, raw+b" "]), self.assertRaises(ValueError):
                study.schedule()

    def test_complete_turns_and_cuts_even_in_the_first_message(self):
        rows = [self.row,
                dict(self.row, replies=["Final: 8", "18"]),
                dict(self.row, replies=["Final: 8", "Final: 18"], cuts=[True, True]),
                dict(self.row, replies=["", "Final: Unknown"]),
                dict(self.row, replies=["6", "Final: True"]),
                dict(self.row, replies=["", "My estimate is 18."]),
                dict(self.row, replies=["", "Final: 17"])]
        record = dict(self.record, records=rows)
        result = study.reference(record, [self.pair]*7, [18]*7)
        self.assertEqual(result["outcomes"], "ccuuuuw")
        self.assertEqual(result["first_numbers"], 2)
        self.assertEqual(result["first_other"], {"non_numeric": 4, "cut": 1})
        self.assertEqual(result["final_other"], {"boolean": 1, "cut": 1, "unknown": 1, "non_numeric": 1})
        self.assertEqual(result["coverage"], 3/7)
        self.assertEqual(result["correct_without_early_number"], 1)
        self.assertEqual(result["total_ms_per_correct"], 35)
        self.assertEqual(result["final"]["first_ms"], 9)
        self.assertEqual(result["timing"]["first_ms"], 10)
        self.assertNotIn("My estimate", json.dumps(result))

    def test_wrong_prompt_checkpoint_decoder_or_partial_histories(self):
        def reject(**change):
            with self.assertRaises(ValueError):
                study.reference(dict(self.record, **change), [self.pair], [18])
        reject(instruction=study.qwen.FORMAT)
        reject(files={"model.safetensors": "different"})
        reject(setup_ns=True)
        reject(gpu_peak_allocated=0)
        reject(records=[])
        reject(records=[self.row]*2)
        for override in (dict(cap=128), dict(mode="sample"), dict(dtype="float32"), dict(revision="?")):
            reject(system=dict(self.record["system"], **override))
        for override in (dict(input=study.history.digest(self.pair[::-1])), dict(replies=["18"]),
                         dict(replies=["18", 18]), dict(replies="18"), dict(ns=True),
                         dict(ns=3, turn_ns=[True, 2]), dict(ns=3, turn_ns=[0, 3]),
                         dict(turn_ns=[1, 2]), dict(cuts=[False, 0]), dict(cuts=[False])):
            reject(records=[dict(self.row, **override)])

    def test_initialization_excluded_from_percentiles_but_in_total_cost(self):
        def row(ms, text):
            return dict(input=self.row["input"], ns=ms*1_000_000, replies=["No idea", text],
                        decisions=[None, None], traces=[None, None])
        data = [row(50, "18"), row(1, "I get 18 pears from 3 × 6."), row(3, "No idea")]
        result = study.score(data, [self.pair]*3, [18]*3, fallback="No idea")
        self.assertEqual(result["outcomes"], "ccu")
        self.assertEqual(result["first_other"], {"fallback": 3})
        self.assertEqual(result["final_other"], {"fallback": 1})
        self.assertEqual(result["timing"], dict(requests=3, first_ms=50, median_ms=2, p95_ms=3, seconds=.054))
        self.assertEqual(result["total_ms_per_correct"], 27)
        changed = study.score([data[0], row(1, "18"), data[2]], [self.pair]*3, [18]*3)
        self.assertNotEqual(changed["answers"], result["answers"])
        missed = study.score([row(1, "Final: 18")], [self.pair], [18])
        self.assertIsNone(missed["total_ms_per_correct"])

    def test_program_proposal_is_not_proof_of_execution(self):
        def row(stage, **trace):
            return dict(decisions=[None, dict(stage=stage) if stage else None], traces=[None, trace])
        cases = [row(None), row(None), row("rejected"), row("no program"), row("excluded amount"),
                 row("program", prior=True), row("program", distance=1)]
        observed = study.routes(cases, [False]+[True]*6)
        self.assertEqual(observed, {"no_candidate": 1, "preempted": 1, "rejected": 1,
                                    "no program": 1, "excluded amount": 1, "executed": 1, "unexecuted": 1})
        with self.assertRaises(ValueError):
            study.routes([row("program")], [False])
