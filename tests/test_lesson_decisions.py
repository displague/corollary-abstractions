"""Keep the positional tie and the target-clarification failure visible."""
from hashlib import sha256
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import lesson_decisions as native


class DecisionReceiptTests(unittest.TestCase):
    def test_no_credit_for_a_correct_number_with_the_other_owner(self):
        history, keys = native.oracle.load()
        i = next(i for i, k in enumerate(keys) if k["answer"] and not k["direct"])
        k = keys[i]
        refs = native.oracle.reference_witness(k)
        self.assertTrue(native.accepted(history[i], k, refs))
        refs["assignments"] = list(reversed(refs["assignments"]))
        self.assertTrue(native.accepted(history[i], k, refs))
        refs["assignments"][0] = refs["assignments"][1]
        self.assertFalse(native.accepted(history[i], k, refs))

    def test_readout_is_an_order_tie(self):
        report = native.saved()
        r = report["evidence"]
        self.assertEqual(len(r["rows"]), 192)
        self.assertEqual(r["identical_claims"], 140)
        a, b = (r["arms"][k] for k in ("review", "order"))
        self.assertEqual(a["codes"], b["codes"])
        self.assertEqual(a["explained"], b["verified"])
        self.assertEqual(len(a["verified"]), 140)
        self.assertEqual(len(a["requested_target"]), 8)
        self.assertEqual(a["a"]["explained_groups"] + a["b"]["explained_groups"], 0)
        self.assertEqual(a["counters"]["changed_store"], 0)
        r["rows"].pop()
        report["semantic_sha256"] = native.digest(r)
        with self.assertRaises(ValueError):
            native.validate(report)

    def test_no_out_of_schedule_fields(self):
        for history in (["what"], ["one\tlabel", "Why?"], ["one\nmore", "Why?"]):
            with self.assertRaisesRegex(ValueError, "transport"):
                native.replay([history])

    def test_pinned_proof_sources_and_mutations(self):
        root = native.originals.HERE/"lesson_proof"
        for name, source in (("lean", "RateTransfer.lean"), ("antt", "Lib.antt")):
            proof = json.loads((root/(name+"-results.json")).read_bytes())
            raw = (root/source).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(proof["source_sha256"], sha256(raw).hexdigest())

            self.assertEqual(proof["accepted"]["exit_code"], 0)
            if name == "lean":
                self.assertEqual(proof["wrong_transfer"]["exit_code"], 1)
            else:
                self.assertEqual(proof["proved_kernel"]["exit_code"], 0)
                self.assertEqual(len(proof["refusals"]), 2)
                for failure in proof["refusals"].values():
                    self.assertEqual(failure["exit_code"], 1)


    def test_new_trail_cannot_lose_a_sibling_or_invent_evidence(self):
        n = native
        n.verify_audit({"gap": "ambiguous"}, None)
        with self.assertRaises(n.oracle.EvidenceError):
            n.verify_audit({"gap": "ambiguous"}, {})
        row = {"plans": [[[0, 1]], [[1, 0]]], "proposals": [{}]}
        for arm in n.ARMS:
            row[arm] = dict(revised=[], excluded=[], live=[0], pending=[], checks=1)
        trail = {arm: dict(failures=[], revisions=[]) for arm in n.ARMS}
        with self.assertRaisesRegex(n.oracle.EvidenceError, "lost branch"):
            n.verify_audit(row, trail)
