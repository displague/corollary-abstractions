"""Protect exact checkpoint paths and signed-off content without loading Torch."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import check_next_assets as assets


class NextAssetsTests(unittest.TestCase):
    def test_ledgers_are_pinned_and_independent(self):
        entries = [assets._entries(assets.RESULTS, *g) for g in assets.GROUPS]
        pairs = [(k, sha) for group in entries for k, sha in group.items()]
        self.assertEqual(len(pairs), 57)
        self.assertEqual(len({k for k, _ in pairs}), 57)
        self.assertEqual(len({sha for _, sha in pairs}), 57)
        payload = "".join(f"{sha}  experiments/results/{k}\n" for k, sha in sorted(pairs))
        self.assertEqual(sha256(payload.encode()).hexdigest(),
                         "70d5ae8a0beece4c9580032e4c9312df2d295eeaa2b79c5d0f44d0de72fe63fe")

    def test_detect_extra_missing_and_changed_weights(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root/"example"
            directory.mkdir()
            arms = [str(i) for i in range(19)]
            keys = [f"{arm}-{seed}" for arm in arms for seed in (11, 23, 47)]
            weights = {}
            for key in keys:
                (directory/(key+".pt")).write_bytes(key.encode())
                weights[key] = dict(sha256=sha256(key.encode()).hexdigest())
            data = json.dumps(dict(weights=weights)).encode()
            (root/"ledger.json").write_bytes(data)
            group = ("example", "ledger", " ".join(arms), sha256(data).hexdigest())
            with patch.object(assets, "GROUPS", (group,)):
                self.assertEqual(len(assets.verify(root)), 57)
                extra = directory/"unexpected.pt"
                extra.write_bytes(b"x")
                with self.assertRaises(ValueError):
                    assets.verify(root)
                extra.unlink()
                first = directory/(keys[0]+".pt")
                first.write_bytes(b"wrong")
                with self.assertRaises(ValueError):
                    assets.verify(root)
                first.unlink()
                with self.assertRaises(ValueError):
                    assets.verify(root)
