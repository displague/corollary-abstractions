"""Check the saved observation independently of the expensive replay."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from experiments import write_module_shadow as shadow


class SettingsReceipt(unittest.TestCase):
    def test_complete_ordered_projection_and_call_structure(self):
        record = Path(shadow.__file__).parent / "results/write_settings.json"
        r = json.loads(record.read_bytes())
        self.assertEqual((r["verdict"], r["tip"], r["worker"]),
                         ("passed", shadow.SETTINGS_TIP, "GuardedWorker"))
        self.assertEqual((r["tests"], r["successes"], r["skipped"]), (103, 103, 0))
        rows = r["trace"]
        self.assertEqual(len(rows), 103)
        payload = "".join(name+"\tok\n" for name in rows).encode()
        self.assertEqual(sha256(payload).hexdigest(), shadow.EXPECTED)
        self.assertEqual(r["sha256"], shadow.EXPECTED)
        pair = ["load", "report"]
        self.assertEqual(rows.pop(shadow.STANDALONE), pair)
        for name, trace in rows.items():
            self.assertEqual(trace, ["delta", *pair, *pair, "return"] * trace.count("delta"), name)
        n = sum(trace.count("delta") for trace in rows.values())
        self.assertEqual((n, r["deltas"], r["loads"], r["reports"]), (58, 58, 117, 117))
        self.assertEqual(r["calls"], {"parsed": 87, "reused": 3135})
        self.assertGreater(r["seconds"], 0)
        self.assertLess(r["seconds"], 1200)
