"""Predict two source changes in CR-P0 and just the matcher in H-P1's input.

Keep the historical censuses sealed. A fresh build must reproduce every byte
after LF normalization and substitution of the individually verified writer
digests. The cold CLI also appends a historical diff against a previous run.
That amendment is frozen by the whole-file digest and cannot be regenerated
by diffing today's registry against itself.

The original Windows .venv reproduced both censuses with live dependency
capture (2 tests in 3.994 s). Portable replay supplies that sealed host input
at capture time so a different interpreter or Lean installation cannot change
the experiment. It still compares the full output, including the host input.
"""

import hashlib
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import build_symbol_census  # noqa: E402
import cold_registry_census  # noqa: E402
import prereg_pins  # noqa: E402

MATCHER = "scripts/match_signatures.py"
ERRATUM = "scripts/erratum_probe.py"
OLD_MATCHER = "77b7a07ac5248a85b1e787887703f2dcdbb9f08eb99bab652b78c61429474869"
OLD_ERRATUM = "6f50215ffddc5fc47a8243da53d487b04a052ad307a0d16c9fa8b747d181fb4a"
DISCLOSURE = "experiments/big_op_disclosure_prereg.json"
SUCCESSOR = "experiments/single_pass_relations_prereg.json"


def _bytes(path: str) -> bytes:
    return (REPO / path).read_bytes().replace(b"\r\n", b"\n")


class RenderProvenance(unittest.TestCase):
    def _sealed(self, path: str, digest: str) -> dict:
        raw = _bytes(path)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, path)
        return json.loads(raw)

    def _advance(self, expected, source, old, report):
        """Allow exactly one input digest to move to its live writer's bytes."""
        live = hashlib.sha256(_bytes(source)).hexdigest()
        self.assertNotEqual(live, old, source)
        block = json.loads(_bytes(report))["provenance"]
        self.assertEqual(block["writer"], source)
        self.assertEqual(block["writer_sha256_lf"], live, report)
        rows = expected["provenance"]["inputs"]
        (row,) = [r for r in rows if r["path"] == source]
        self.assertEqual(row["sha256_lf"], old, source)
        row["sha256_lf"] = live
        return live

    def _advance_matcher(self, expected):
        live = self._advance(
            expected, MATCHER, OLD_MATCHER, "reports/signature_matches.json"
        )
        prereg = json.loads(_bytes(DISCLOSURE))
        (row,) = [r for r in prereg["frozen"] if r["role"] == "parser"]
        self.assertEqual(row["path"], MATCHER)
        self.assertEqual(row["sha256_lf"], OLD_MATCHER)
        pin = prereg_pins.resolve_pin(
            prereg, row, prereg_path=DISCLOSURE, repo_root=REPO
        )
        self.assertEqual(
            pin, {"source": SUCCESSOR, "hops": [SUCCESSOR], "sha256_lf": live}
        )
        (successor,) = json.loads(_bytes(SUCCESSOR))["frozen"]
        self.assertEqual(successor["sha256_lf"], live)
        self.assertEqual(successor["supersedes"]["sha256_lf"], OLD_MATCHER)

    def test_symbol_census_only_the_matcher_digest_moves(self):
        expected = self._sealed(
            "experiments/symbol_census.json",
            "2083be5d25e36bc8ca58a3a7b994d773ea0029521dc775cba93dd1ad689fbc2e",
        )
        self._advance_matcher(expected)
        actual = build_symbol_census.build_census(REPO)
        self._compare(actual, expected)

    def test_cold_registry_only_two_writer_digests_move(self):
        expected = self._sealed(
            "experiments/cold_registry_census.json",
            "d702a5c33f768c07ddb0ec043dd774c302aaab101246a3372dfb32835f6296b9",
        )
        self._advance_matcher(expected)
        self._advance(expected, ERRATUM, OLD_ERRATUM, "experiments/erratum_probe.json")
        with patch.object(
            cold_registry_census,
            "capture_external_deps",
            return_value=deepcopy(expected["external_deps_seed"]),
        ) as capture:
            actual = cold_registry_census.build_census(REPO)
        capture.assert_called_once_with(REPO)
        self.assertNotIn("amendment", actual)
        self.assertEqual(expected["amendment"]["new_seal"], actual["census_seal"])
        actual["amendment"] = expected["amendment"]
        self._compare(actual, expected)

    def _compare(self, actual, expected):
        # Both CLIs use this encoding. Comparing bytes distinguishes e.g.
        # true from 1, preserves order and catches extra fields on either side.
        def encode(document):
            return (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode()

        self.assertEqual(encode(actual), encode(expected))
