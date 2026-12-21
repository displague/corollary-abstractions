"""Offline controls for the one-report reuse experiment."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from experiments import reuse_probe as probe


class ReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.expected = probe.snapshot(probe.ROOT)
        cls.entry, hit = probe.evaluate()
        if hit or cls.entry.payload != cls.expected:
            raise AssertionError("empty store did not produce the reference")

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source_file = self.root / probe.SOURCE
        self.reference = self.root / probe.EXPECTED
        self.reference.parent.mkdir()
        self.source_file.write_bytes(self.source)
        self.reference.write_bytes(self.expected)

    def test_match_an_independent_command_and_skip_only_generation(self):
        actual = probe.launch([str(self.source_file)])
        self.assertEqual(actual, self.entry.payload)
        self.assertEqual(json.loads(actual)["schema"], "paired_episodes/1")
        # Synthetic neighbours include a module that would shadow the
        # real standard library if the script directory were on sys.path.
        for name in ("README.md", "natural_chat.py", "results/natural_reader_v2.pt",
                     "write_stage.py", "random.py"):
            (self.root / name).write_bytes(b"raise RuntimeError('unexpected import')")
        self.assertEqual(probe.launch([str(self.source_file)]), actual)
        with patch.object(probe, "launch", wraps=probe.launch) as worker:
            result, hit = probe.evaluate(self.entry, self.root)
        worker.assert_called_once()
        self.assertTrue(hit)
        self.assertIs(result, self.entry)

    def test_input_runtime_and_payload_corruption_each_force_recomputation(self):
        for changed in (dict(inputs=""), dict(runtime=""), dict(payload=b"{}")):
            with self.subTest(field=next(iter(changed))):
                result, hit = probe.evaluate(replace(self.entry, **changed), self.root)
                self.assertFalse(hit)
                self.assertEqual(result, self.entry)

    def test_real_runtime_change_invalidates_matching_parent_inputs(self):
        # Switch optimization in the child only. The request sent by the
        # parent and the generator bytes are exactly the same.
        launch = probe.launch

        def optimize(args, data):
            return launch(["-O", *args], data)

        with patch.object(probe, "launch", side_effect=optimize):
            result, hit = probe.evaluate(self.entry, self.root)
        self.assertFalse(hit)
        self.assertEqual(result.inputs, self.entry.inputs)
        self.assertNotEqual(result.runtime, self.entry.runtime)
        self.assertEqual(result.payload, self.entry.payload)

    def test_changed_generator_or_missing_input_cannot_run(self):
        with patch.object(probe, "launch") as worker:
            self.source_file.write_bytes(self.source + b"\nimport os\n")
            with self.assertRaises(ValueError):
                probe.evaluate(self.entry, self.root)
            self.source_file.write_bytes(self.source)
            self.reference.unlink()
            with self.assertRaises(ValueError):
                probe.evaluate(self.entry, self.root)
            worker.assert_not_called()

    def test_changed_reference_fails_after_fresh_run(self):
        self.reference.write_bytes(b"{}\n")
        with patch.object(probe, "launch", wraps=probe.launch) as worker:
            with self.assertRaisesRegex(ValueError, "fresh report"):
                probe.evaluate(self.entry, self.root)
        worker.assert_called_once()

    def test_mutation_during_lookup_rejects_even_a_matching_result(self):
        launch = probe.launch

        def mutate(*args):
            output = launch(*args)
            self.reference.write_bytes(b"{}\n")
            return output

        with patch.object(probe, "launch", side_effect=mutate):
            with self.assertRaisesRegex(ValueError, "unstable"):
                probe.evaluate(self.entry, self.root)

    def test_worker_guard_rejects_an_undeclared_read_even_if_approved(self):
        # Simulate an erroneous source approval. The previously returned
        # report must not mask the new read.
        amended = self.source + b"\nopen('unexpected-input')\n"
        self.source_file.write_bytes(amended)
        with patch.object(probe, "APPROVED", sha256(amended).hexdigest()):
            with self.assertRaises(subprocess.CalledProcessError) as error:
                probe.evaluate(self.entry, self.root)
        self.assertIn(b"unexpected report dependency", error.exception.stderr)

    def test_no_success_on_failed_worker(self):
        key = self.entry.runtime.encode()
        for bad in (b"", b"computed " + key + b"\n", b"reuse " + key,
                    b"reuse " + b"0" * 64 + b"\n", b"reuse " + key + b"\nextra"):
            with patch.object(probe, "launch", return_value=bad):
                with self.assertRaises(ValueError):
                    probe.evaluate(self.entry, self.root)


if __name__ == "__main__":
    unittest.main()
