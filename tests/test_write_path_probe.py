"""Synthetic fingerprints and fixture cleanup checks, no real WRITE tests."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from experiments import write_path_probe as probe


def example():
    row = dict(name="0"*64, payload="1"*64, candidate={"seed_source_sha256": "2"*64},
               receipt={"record_id": "3"*64, "outcome": "refused"})
    return {name: [deepcopy(row) for _ in range(1 + (name == probe.CASES[1]))]
            for name in probe.CASES}


class ProbeTest(unittest.TestCase):
    def test_saved_contrasts_preserve_unmodified_receipt_differences(self):
        folder = Path(probe.__file__).parent/"results"
        first = json.loads((folder/"write_order.json").read_bytes())
        probe_run = json.loads((folder/"write_path.json").read_bytes())
        self.assertEqual(probe_run["logs"], {k: v["log_sha256"] for k, v in first["observations"].items()})
        self.assertEqual(probe_run["logs"], probe.PINS)
        self.assertEqual(probe_run["tip"], probe.TIP)
        self.assertEqual(probe_run["verdict"], "observed")
        self.assertEqual(probe_run["roster_sha256"], probe.order.digest(probe.CASES))
        self.assertEqual([probe_run[k] for k in ("cases", "successes", "matcher_calls", "readbacks",
                                                 "relative_matches_saved")], [6, 24, 0, 28, 4])
        expected = [[i, j] for i, name in enumerate(probe.CASES)
                    for j in first["differences"][name]["receipts"]]
        fixed = dict(names=0, payloads=0, changed=0, same_positions_as_saved=False,
                     positions_sha256=sha256(b"[]").hexdigest(), candidate_fields={}, receipt_fields={})
        moved = dict(names=6, payloads=6, changed=6, same_positions_as_saved=True,
                     positions_sha256=sha256(json.dumps(expected).encode()).hexdigest(),
                     candidate_fields={"corpus": 1, "seed_source_sha256": 6},
                     receipt_fields={"checks": 1, "record_id": 6, "refusal": 1})
        self.assertEqual(probe_run["comparisons"],
                         dict(order_a=fixed, order_b=fixed, path_forward=moved, path_reverse=moved))

    def test_results_are_indexed_by_test_not_execution_order(self):
        left = example()
        right = dict(reversed(list(deepcopy(left).items())))
        result = probe.comparison(left, right)
        self.assertFalse(result["same_positions_as_saved"])
        self.assertEqual(result["changed"], 0)
        for events in right.values():
            events[0]["name"] = "4"*64
            events[0]["payload"] = "5"*64
            events[0]["candidate"]["seed_source_sha256"] = "6"*64
            events[0]["receipt"]["record_id"] = "7"*64
        result = probe.comparison(left, right)
        self.assertTrue(result["same_positions_as_saved"])
        self.assertEqual(result["names"], 6)
        self.assertEqual(result["payloads"], 6)
        self.assertEqual(result["candidate_fields"], {"seed_source_sha256": 6})
        self.assertEqual(result["receipt_fields"], {"record_id": 6})
        right[probe.CASES[1]][1]["payload"] = "8"*64
        result = probe.comparison(left, right)
        self.assertFalse(result["same_positions_as_saved"])
        self.assertEqual(result["names"], 6)
        self.assertEqual(result["payloads"], 7)

    def test_missing_or_extra_receipt_is_never_equal(self):
        right = example()
        right[probe.CASES[1]].pop()
        with self.assertRaises(ValueError):
            probe.comparison(example(), right)
        del right[probe.CASES[1]]
        with self.assertRaises(ValueError):
            probe.comparison(example(), right)

    def test_digest_is_of_actual_bytes(self):
        writer = SimpleNamespace(stage_write=lambda: None, _write_receipt_atomic=lambda: None,
                                 _measure_matcher_delta=lambda: None)
        with TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            observed = probe.Capture(parent, "a", probe.CASES, writer)
            control = observed.directory(prefix="write-stage-test-")
            staging = Path(control.name)/"repo"/"staging"
            staging.mkdir(parents=True)
            record = SimpleNamespace(record_id="a"*64, payload=lambda: {})
            receipt = dict(record_id=record.record_id, matcher_delta=None,
                           working_tree_integrity={"byte_identical": True})
            data = (json.dumps(receipt)+"\n").encode()
            name = record.record_id+".json"
            (staging/name).write_bytes(data)
            observed.proposals = [record]
            observed.calls = [(staging, name, data)]
            control.cleanup()
            event, = observed.results[probe.CASES[0]]
            self.assertEqual(event["payload"], sha256(data).hexdigest())
            self.assertFalse(Path(control.name).exists())
            self.assertNotIn(str(parent), json.dumps(observed.results))
            control = observed.directory(prefix="write-stage-test-")
            staging.mkdir(parents=True)
            (staging/name).write_bytes(data.strip())
            observed.names = (probe.CASES[0], probe.CASES[2])
            observed.proposals = [record]
            observed.calls = [(staging, name, data)]
            with self.assertRaisesRegex(ValueError, "readback"):
                control.cleanup()
            self.assertFalse(Path(control.name).exists())

    def test_outside_parent_and_replaced_identity_refused(self):
        writer = SimpleNamespace(stage_write=lambda: None, _write_receipt_atomic=lambda: None,
                                 _measure_matcher_delta=lambda: None)
        with TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            with self.assertRaises(ValueError):
                probe.Capture(parent, "..", probe.CASES, writer)
            with self.assertRaises(ValueError):
                probe.identity(parent, parent)
            observed = probe.Capture(parent, "a", probe.CASES, writer)
            control = observed.directory(prefix="write-stage-test-")
            observed.owner = (-1, -1)
            with self.assertRaisesRegex(ValueError, "changed fixture"):
                control.cleanup()
            self.assertTrue(Path(control.name).exists())


if __name__ == "__main__":
    unittest.main()
