"""One conversation, four ways in: prompt, Rust binary, both HTTP APIs.

Runs only where the native session is built and qualified. Replace it with a
Rust client once Rust hosts the HTTP endpoints.
"""
from pathlib import Path
import sys
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "experiments")]
import live_session_check as live
import ordinary_native

REPORT = "There are 4 lemons in the bowl. There are 9 lemons in the fridge."
HISTORIES = {
    "parts and total": [
        (REPORT, None),
        ("How many lemons are in the bowl?", "that's 4 lemons"),
        ("How many lemons are there in total?", "comes to 13 lemons"),
        ("How many lemons are in the fridge?", "that's 9 lemons"),
    ],
    "after an unread question": [
        (REPORT, None),
        ("How many lemons did I steal yesterday?", None),
        ("How many lemons are there altogether?", "comes to 13 lemons"),
    ],
    "one claim per amount": [
        ("We've got 9 lemons in the shed door and another 4 on the desk.", None),
        ("How many are on the desk?", "that's 4 lemons"),
        ("How many lemons is that altogether?", "comes to 13 lemons"),
        ("Oops, it has 7 lemons.", None),
        ("How many are on the desk?", None),
    ],
    "a rate, a change and undo": [
        ("I can wash 14 windows an hour.", None),
        ("How many in 3 hours?", "that's 42 windows"),
        ("What if I do 20 an hour?", "that's 60 windows"),
        ("Go back to the first speed.", "that's 42 windows"),
        ("My brother is a bit faster, maybe.", None),
    ],
    "calculation": [("17 * (4 + 3) - 20", "99")],
}


@unittest.skipUnless(ordinary_native.available() and live.RUST.is_file(),
                     "Build and qualify the ordinary native session first")
class LiveInterfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import serve_chat
        cls.server, _ = serve_chat.build_server(ROOT, 0)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def test_every_interface_gives_the_rust_reply(self):
        base = f"http://127.0.0.1:{self.server.server_port}"
        for name, script in HISTORIES.items():
            turns = live.check_history(base, [line for line, _ in script])["turns"]
            self.assertEqual(len(turns), len(script))
            for (line, expected), row in zip(script, turns, strict=True):
                with self.subTest(name, line=line):
                    # The prompt may hand a refusal to the older engine.
                    checks = [k for k in row if k.endswith("_match")
                              and not (k == "cli_text_match" and row["rust"]["kind"] == "defer")]
                    self.assertEqual([k for k in checks if not row[k]], [])
                    self.assertEqual(row["rust"]["evidence"]["writes"], 0)
                    if expected:
                        self.assertEqual(row["rust"]["kind"], "answer")
                        self.assertIn(expected, row["rust"]["text"])


if __name__ == "__main__":
    unittest.main()
