"""Synthetic, offline checks for the frozen-token-logit adapter."""
import os
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import event_proposals as adapter
import event_reader
from event_roles import tokens


# Invented turns only. Explicitly distinguish mode context from the raw wording.
CASES = (
    ("Ixra", "pos"),
    ("Yen  waited", "source"),
    ("Via a gate, Kiva welded 3 discs while Olna watched.", "source"),
    ("Which  discs did Olna weld\tnear Kiva?", "query"),
    ("Zefra walked, then\nZefra talked.", "pos"),
    (" ".join(["Uxxa", "spelled", "atoms", "in", "order"] * 19), "source"),
    ("." * 95, "pos"),
)


class FrozenEventProposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (event_reader.BASE/"event-roles"/adapter.ARM).is_dir():
            raise unittest.SkipTest("Joint event checkpoint bundle absent")
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        cls.network = patch("socket.socket.connect", side_effect=AssertionError("offline"))
        cls.connect_ex = patch("socket.socket.connect_ex", side_effect=AssertionError("offline"))
        cls.connect = cls.network.start()
        cls.ex = cls.connect_ex.start()
        cls.addClassCleanup(cls.network.stop)
        cls.addClassCleanup(cls.connect_ex.stop)
        cls.cpu = adapter.EventProposals()
        path = os.environ.get("EVENT_PROPOSALS_LIBRARY")
        cls.rust = adapter.EventProposals(Path(path)) if path else None

    @classmethod
    def tearDownClass(cls):
        cls.connect.assert_not_called()
        cls.ex.assert_not_called()

    def test_raw_scores_and_reference_token_alignment(self):
        for raw, mode in CASES:
            with self.subTest(raw=raw, mode=mode):
                result = self.cpu.propose(raw, source_id="invented/3", mode=mode)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["source_id"], "invented/3")
                self.assertEqual(result["tag_order"], list(adapter.TAGS))
                self.assertEqual(result["trace"]["receipt_sha256"], event_reader.PIN)
                addresses = result["token_addresses"]
                words = tokens(raw)
                self.assertEqual(tuple(raw[a["start"]:a["end"]] for a in addresses), words)
                self.assertEqual([a["index"] for a in addresses], list(range(len(words))))
                self.assertEqual([s["seed"] for s in result["seeds"]], [11, 23, 47])
                self.assertNotIn("raw", result)
                for row, model in zip(result["seeds"], self.cpu.models, strict=True):
                    x = event_reader.fit.prepare(words, mode, model.vocab)
                    ids = event_reader.fit.reader.inputs([x], model.vocab, False)
                    self.assertEqual([a["input_id"] for a in addresses], ids[0, 1:len(words)+1].tolist())
                    self.assertEqual(result["trace"]["mode_input_id"], ids[0, 0].item())
                    good, tags = model(ids)
                    self.assertEqual(row["presence_logits"], good[0].tolist())
                    self.assertEqual(row["mode_logits"], tags[0, :, 0].tolist())
                    self.assertEqual(row["token_logits"], tags[0, :, 1:len(words)+1].T.tolist())
                    self.assertEqual(row["backend"], "torch")
                    # The old vote, when needed, can be recovered from these
                    # logits; this is a test, not an output filter.
                    old_gate, old_tags = event_reader.typed.source.vote(model, x)
                    self.assertEqual(bool(np.argmax(row["presence_logits"])), old_gate)
                    self.assertEqual(np.argmax(row["token_logits"], axis=1).tolist(), old_tags[1:])

    def test_unsupported_context_never_truncates(self):
        for raw, reason in (("", "empty"), (" \n\t", "empty"), ("Zé", "non_ascii"),
                            ("x" * 601, "character_limit"), ("." * 96, "token_limit")):
            result = self.cpu.propose(raw, source_id="invented/4", mode="query")
            self.assertEqual(result["status"], "unsupported")
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["token_addresses"], [])
            self.assertEqual(result["seeds"], [])
        with self.assertRaises(ValueError):
            self.cpu.propose("Zen", source_id="invented/5", mode="unknown")

    def test_native_per_seed_logit_parity(self):
        if self.rust is None:
            self.skipTest("trusted locally built library not supplied")
        worst = 0.
        for raw, mode in CASES:
            reference = self.cpu.propose(raw, source_id="invented/6", mode=mode)
            actual = self.rust.propose(raw, source_id="invented/6", mode=mode)
            self.assertEqual(actual["token_addresses"], reference["token_addresses"])
            for left, right in zip(reference["seeds"], actual["seeds"], strict=True):
                self.assertEqual(left["seed"], right["seed"])
                self.assertEqual(left["weights_sha256"], right["weights_sha256"])
                self.assertEqual(right["backend"], "rust")
                self.assertLessEqual(right["qualification_max_abs"], adapter.native.TOLERANCE)
                for k in ("presence_logits", "mode_logits", "token_logits"):
                    difference = np.abs(np.array(left[k]) - np.array(right[k]))
                    worst = max(worst, difference.max())
                    np.testing.assert_allclose(left[k], right[k], rtol=0, atol=adapter.native.TOLERANCE)
                    np.testing.assert_array_equal(np.argmax(left[k], axis=-1), np.argmax(right[k], axis=-1))
        print(f"Native synthetic maximum absolute logit drift: {worst:.9g}")

    def test_native_ties_and_retry_are_distinct(self):
        if self.rust is None:
            self.skipTest("trusted locally built library not supplied")
        raw = "Ixxa folded rils."
        normal = self.cpu.propose(raw, source_id="invented/7", mode="pos")
        # All equal logits are uninterpreted evidence, so valid ties survive.
        with patch.object(self.rust.native[0], "logits", return_value=adapter.native.Scores()):
            tied = self.rust.propose(raw, source_id="invented/7", mode="pos")
        row = tied["seeds"][0]
        self.assertEqual(row["backend"], "rust")
        self.assertEqual(row["token_logits"], [[0., 0., 0., 0.]] * len(tokens(raw)))
        with patch.object(self.rust.native[0], "logits", side_effect=ValueError("invented failure")):
            fallback = self.rust.propose(raw, source_id="invented/7", mode="pos")
        self.assertEqual(fallback["seeds"][0]["backend"], "torch-retry")
        self.assertEqual(fallback["seeds"][0]["token_logits"], normal["seeds"][0]["token_logits"])
        self.assertEqual(fallback["seeds"][1]["backend"], "rust")


if __name__ == "__main__":
    unittest.main()
