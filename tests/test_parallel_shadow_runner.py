"""Cheap controls for coordinator isolation; no imports of research or WRITE modules."""
import os
from pathlib import Path
import subprocess
import queue
import threading
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from experiments.parallel_shadow import run_parallel as run


class Coordinator(unittest.TestCase):
    def test_environment(self):
        # Restoring the real environment can lose empty Git values on Windows.
        source = {"GIT_DIR": "bad", "PYTHONPATH": "bad", "EXAMPLE": "keep", "EMPTY": ""}
        original = source.copy()
        with patch.object(run, "os", SimpleNamespace(environ=source)):
            temp = Path.cwd() / "fake-temp"
            env = run.child_env(temp)
        self.assertEqual(source, original)
        self.assertEqual(env["EMPTY"], "")
        self.assertNotIn("GIT_DIR", env)
        self.assertNotIn("PYTHONPATH", env)
        self.assertEqual(env["EXAMPLE"], "keep")
        self.assertEqual(env["TEMP"], env["TMP"])
        self.assertEqual(env["TEMP"], str(temp))
        self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")

    def test_process_tree_containment(self):
        # Wait on stdin, so no child process work can occur before attachment.
        with run.Containment() as containment:
            proc = subprocess.Popen([sys.executable, "-B", "-c", "import sys; print(sys.stdin.readline().strip())"],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    start_new_session=os.name != "nt")
            containment.attach(proc)
            output, _ = proc.communicate(b"contained\n", timeout=10)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(output.strip(), b"contained")

    def test_containment_cleanup(self):
        with run.Containment() as containment:
            proc = subprocess.Popen([sys.executable, "-B", "-c", "import sys; sys.stdin.read()"],
                                    stdin=subprocess.PIPE,
                                    start_new_session=os.name != "nt")
            containment.attach(proc)
        proc.stdin.close()
        self.assertIsNotNone(proc.returncode)


    @unittest.skipUnless(os.name == "nt", "Windows Job Object check")
    def test_descendant_containment(self):
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        code = ("import sys, subprocess; sys.stdin.readline(); "
                "p = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(30)']); "
                "print(p.pid, flush=True); sys.stdin.read()")
        handle = None
        try:
            with run.Containment() as containment:
                proc = subprocess.Popen([sys.executable, "-B", "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
                containment.attach(proc)
                proc.stdin.write(b"start\n")
                proc.stdin.flush()
                reply = queue.Queue()
                reader = threading.Thread(target=lambda: reply.put(proc.stdout.readline()), daemon=True)
                reader.start()
                pid = int(reply.get(timeout=10))
                reader.join(timeout=1)
                handle = kernel.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE
                self.assertTrue(handle)
                self.assertEqual(kernel.WaitForSingleObject(handle, 0), 258)
            self.assertEqual(kernel.WaitForSingleObject(handle, 5000), 0)
        finally:
            if handle:
                kernel.CloseHandle(handle)
            if 'proc' in locals():
                proc.stdin.close()
                proc.stdout.close()

    def test_posix_cleanup_even_after_leader_exit(self):
        from unittest.mock import Mock
        proc = Mock(pid=5)
        proc.poll.return_value = 0
        with patch.object(run.os, "name", "posix"), patch.object(run.os, "killpg", create=True) as kill, \
                patch.object(run.signal, "SIGKILL", 9, create=True):
            with run.Containment() as containment:
                containment.attach(proc)
            kill.assert_called_once_with(proc.pid, 9)
            proc.wait.assert_called_once()

    def test_source_pin_refusal(self):
        ordinary = {"rows": [], "trace": {}, "report_hashes": {}}
        native = {"binary_sha256": "different", "actual": ordinary}
        validated = {"validator_sha256": "validator", "actual": ordinary}
        manifest = {"binary": "binary", "driver/experiments/validation_trial.py": "validator"}
        with self.assertRaisesRegex(ValueError, "Native executable differs"):
            run.validate_refs_manifest((ordinary, native, validated), manifest)


if __name__ == "__main__":
    unittest.main()
