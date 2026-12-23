"""Synthetic checks for the order comparison. Never launches a WRITE replay."""
from contextlib import redirect_stdout
from copy import deepcopy
from functools import partial
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments import write_order_shadow as shadow, write_path_probe as probe


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def example(order):
    # Borrow only the prior roster, traces and measurements. All output hashes
    # and receipt counts here are artificial.
    path = Path(shadow.__file__).parent / "results/write_settings.json"
    log = json.loads(path.read_bytes())
    rows = list(log["trace"])
    if order == "reverse":
        rows.reverse()
    reports, receipts = {}, {}
    for name in rows:
        reports[name] = [fingerprint(i) for i in range(log["trace"][name].count("report"))]
        injected = name == shadow.ROLLBACK
        receipts[name] = [dict(name="0"*64, payload="1"*64, readback="1"*64,
                               accepted=False, injected=injected, raised=None)]
        if injected:
            receipts[name].append(dict(name="2"*64, payload="3"*64, readback=None,
                                       accepted=True, injected=True, raised="OSError"))
    return dict(log, order=order, checkout_sha256="4"*64, rows=rows,
                execution_sha256=shadow.digest(rows), report_hashes=reports,
                receipts=receipts, receipt_calls=sum(map(len, receipts.values())))


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.forward = example("forward")
        self.reverse = example("reverse")

    def test_ordered_rows_independent_of_json_object_key_order(self):
        self.reverse["calls"] = {"parsed": 88, "reused": 3134}
        saved = json.loads(json.dumps(self.reverse, sort_keys=True))
        self.assertEqual(shadow.compare(self.forward, saved)["differences"], {})

    def test_differences_include_order_and_failed_attempts_and_extra_writes(self):
        rev = self.reverse
        name = next(k for k, row in rev["report_hashes"].items()
                    if len(row) == 2 and k != shadow.ROLLBACK)
        rev["report_hashes"][name].reverse()
        rev["receipts"][name][0].update(payload="a"*64, readback="a"*64)
        rev["receipts"][name].append(deepcopy(rev["receipts"][name][0]))
        rev["receipt_calls"] += 1
        rev["receipts"][shadow.ROLLBACK][1]["payload"] = "b"*64
        self.assertEqual(shadow.compare(self.forward, rev)["differences"], {
            name: {"report_hashes": [0, 1], "receipts": [0, 1]},
            shadow.ROLLBACK: {"receipts": [1]},
        })

    def test_wrong_order_even_with_recomputed_execution_digest(self):
        rev = self.reverse
        rev["rows"].reverse()
        rev["execution_sha256"] = shadow.digest(rev["rows"])
        with self.assertRaisesRegex(ValueError, "roster"):
            shadow.compare(self.forward, rev)

    def test_balanced_trace_changes_and_untrusted_logs_are_rejected(self):
        rollback = shadow.ROLLBACK
        direct = shadow.prior.STANDALONE
        other = next(k for k, v in self.reverse["trace"].items() if not v)
        for mutation in (
            lambda r: r.update(verdict="failed"),
            lambda r: r.update(checkout_sha256="a"*64),
            lambda r: r.update(seconds=float("nan")),
            lambda r: r.update(read_write_bytes=[2, -1]),
            lambda r: r["calls"].update(fallback_loads=1),
            lambda r: r["trace"].update({direct: [], other: ["load", "report"]}),
            lambda r: r["report_hashes"][direct].clear(),
            lambda r: r["report_hashes"].update({direct: [None]}),
            lambda r: r["receipts"].pop(other),
            lambda r: r["receipts"][other][0].update(readback="9"*64),
            lambda r: r["receipts"][rollback][1].update(raised=None),
            lambda r: r["receipts"][rollback].reverse(),
        ):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                log = deepcopy(self.reverse)
                mutation(log)
                shadow.compare(self.forward, log)


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.logs = {k: example(k) for k in ("forward", "reverse")}
        for log in self.logs.values():
            log["checkout_sha256"] = sha256(os.fsencode(self.directory)).hexdigest()
            events = log["receipts"][probe.CASES[1]]
            events.append(deepcopy(events[0]))
            log["receipt_calls"] += 1
        samples = self.logs["reverse"]["receipts"]
        for name in probe.CASES:
            samples[name][0].update(name="8"*64, payload="9"*64, readback="9"*64)

    def write(self, newline=b"\n"):
        pins = {}
        for direction, log in self.logs.items():
            raw = json.dumps(log, indent=2).encode().replace(b"\n", newline)
            (self.directory/f"orderwrite-{direction}.json").write_bytes(raw)
            pins[direction] = sha256(raw).hexdigest()
        return pins

    def test_replicate_keeps_byte_digests_and_field_differences(self):
        hashes = self.write(b"\r\n")
        with self.assertRaisesRegex(ValueError, "different saved evidence"):
            probe.inputs(self.directory, self.directory)
        actual, pins = probe.inputs(self.directory, self.directory, replicate=True)
        self.assertEqual(actual, self.logs)
        self.assertEqual(pins, hashes)
        result = shadow.projection(self.directory)
        self.assertEqual(result["differences"], {k: {"receipts": [0]} for k in probe.CASES})
        self.assertNotIn("checkout_sha256", json.dumps(result))
        for direction, row in result["observations"].items():
            self.assertEqual(row["log_sha256"], hashes[direction])
            self.assertEqual(row["receipts_sha256"], fingerprint(self.logs[direction]["receipts"]))
            self.assertEqual(row["reports_sha256"], fingerprint(self.logs[direction]["report_hashes"]))
            self.assertEqual(row["readbacks"]+row["failures"], row["receipt_calls"])
        changed = self.write()
        second = shadow.projection(self.directory)["observations"]
        for direction, row in result["observations"].items():
            self.assertNotEqual(hashes[direction], changed[direction])
            self.assertEqual(second[direction], dict(row, log_sha256=changed[direction]))

    def test_replication_rejects_wrong_checkout_or_contrast(self):
        self.write()
        with self.assertRaisesRegex(ValueError, "checkout"):
            probe.inputs(self.directory, self.directory.parent, replicate=True)
        first = probe.CASES[0]
        target = self.logs["reverse"]["receipts"][first][0]
        saved = target.copy()
        for fields in (dict(name="0"*64), dict(payload="1"*64, readback="1"*64),
                       dict(accepted=True)):
            with self.subTest(fields=fields):
                target.update(saved, **fields)
                self.write()
                with self.assertRaisesRegex(ValueError, "different receipt fields"):
                    probe.inputs(self.directory, self.directory, replicate=True)
        target.update(self.logs["forward"]["receipts"][first][0])
        self.write()
        with self.assertRaisesRegex(ValueError, "different contrast"):
            probe.inputs(self.directory, self.directory, replicate=True)

    def test_retained_projection_preserves_six_real_receipt_differences(self):
        path = Path(shadow.__file__).parent/"results"/"write_order.json"
        result = json.loads(path.read_bytes())
        self.assertEqual(result["tests"], 103)
        self.assertEqual(result["differences"], {k: {"receipts": [0]} for k in probe.CASES})
        records = result["observations"]
        self.assertEqual(set(records), set(probe.PINS))
        for direction, row in records.items():
            self.assertEqual(result[direction+"_calls"], {"parsed": 87, "reused": 3135})
            self.assertEqual(row["tip"], probe.TIP)
            self.assertEqual(row["sha256"], shadow.prior.EXPECTED)
            self.assertEqual(row["log_sha256"], probe.PINS[direction])
            self.assertEqual((row["reports"], row["deltas"]), (117, 58))
            self.assertEqual((row["receipt_calls"], row["readbacks"], row["failures"]), (135, 134, 1))
            self.assertEqual(row["read_write_bytes"], [67469247753, 11062404702])
            self.assertEqual(row["reports_sha256"],
                             "79f957e9cd9dda76755e442e1d399666feb32c52d62a26c75ec748e1b415ce99")
        self.assertEqual(records["forward"]["execution_sha256"], shadow.prior.EXPECTED)
        self.assertEqual(records["reverse"]["execution_sha256"], shadow.digest(self.logs["reverse"]["rows"]))
        self.assertEqual(records["forward"]["receipts_sha256"],
                         "4930d91af26c96f605b5996c5a9de9edca23dd4544036a839b7b0042295e9c42")
        self.assertEqual(records["reverse"]["receipts_sha256"],
                         "3e10ee21c307a6306f3f57ffada8ba8e2fd683c50f786de4af72b56598c7d687")


class ObservationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.writer = SimpleNamespace(_measure_matcher_delta=None)
        matcher = SimpleNamespace(build_report=lambda nodes, problems: dict(nodes=nodes))
        profile = SimpleNamespace(writer=self.writer, matcher=matcher)
        self.hooks = shadow.Observations(SimpleNamespace(
            GuardedWorker=dict, fingerprint=fingerprint, profile=profile))
        self.hooks.startTest(self)

    def test_report_hash_precedes_mutation_and_hash_failure_does_not_change_return(self):
        hooks = self.hooks
        hooks.pending = ([1], [])
        report = hooks.build_report(*hooks.pending)
        expected = fingerprint(report)
        report["nodes"].clear()
        hooks.pending = ([object()], [])
        self.assertIs(hooks.build_report(*hooks.pending)["nodes"][0].__class__, object)
        self.assertEqual(hooks.report_hashes[self.id()], [expected, None])

    def test_injected_exception_and_delegated_success_observed_once_each(self):
        hooks = self.hooks
        directory = self.directory
        data = b"secret bytes"

        def write(directory, expected, name, payload):
            (directory / name).write_bytes(payload)
            return 42

        self.writer._write_receipt_atomic = partial(hooks.observe, write, False)
        real = self.writer._write_receipt_atomic
        error = OSError("secret error")

        def failing_wr(directory, expected, name, payload):
            if name.endswith(".accepted.json"):
                raise error
            return real(directory, expected, name, payload)

        with patch.dict(sys.modules, write_stage=self.writer):
            with hooks.fixture_patch("write_stage._write_receipt_atomic", side_effect=failing_wr):
                wrapped = self.writer._write_receipt_atomic
                self.assertEqual(wrapped(directory, directory, "secret.json", data), 42)
                with self.assertRaises(OSError) as caught:
                    wrapped(directory, directory, "secret.accepted.json", data)
                self.assertIs(caught.exception, error)
                self.assertEqual(wrapped.call_count, 2)
        events = hooks.receipts[self.id()]
        staged, failed = events
        self.assertNotIn("secret", json.dumps(events))
        self.assertEqual(staged["readback"], sha256(data).hexdigest())
        self.assertEqual((failed["raised"], failed["readback"]), ("OSError", None))
        self.assertTrue(staged["injected"] and failed["injected"])

    def test_missing_and_wrong_bytes_are_observable_and_real_failures_propagate(self):
        def missing(*args):
            return 1

        def corrupt(directory, expected, name, payload):
            (directory / name).write_bytes(payload + b"!")

        def fail(*args):
            raise PermissionError()

        args = False, self.directory, self.directory, "x", b"data"
        self.assertEqual(self.hooks.observe(missing, *args), 1)
        self.hooks.observe(corrupt, *args)
        with self.assertRaises(PermissionError):
            self.hooks.observe(fail, *args)
        absent, wrong, failed = self.hooks.receipts[self.id()]
        self.assertIsNone(absent["readback"])
        self.assertNotEqual(wrong["payload"], wrong["readback"])
        self.assertEqual(failed["raised"], "PermissionError")

    def test_failed_verification_retains_metrics_without_stdout_or_error_details(self):
        def fail(metrics):
            print("private output")
            metrics["seconds"] = 123
            raise ValueError("private path")
        out = StringIO()
        with (patch.object(sys, "argv", ["driver", "reverse"]),
              patch.object(shadow, "replay", fail), redirect_stdout(out)):
            self.assertEqual(shadow.main(), 1)
        self.assertNotIn("private", out.getvalue())
        log = json.loads(out.getvalue())
        self.assertEqual((log["seconds"], log["verdict"]), (123, "failed"))
