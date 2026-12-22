"""Training-only regression checks. The nearest-neighbor test needs no model cache."""

from importlib.util import find_spec
import unittest
from unittest.mock import patch

if find_spec("torch"):
    import torch
    from experiments.owner_choice import learn
    from experiments.owner_replay import attribute


@unittest.skipUnless(find_spec("torch"), "Optional Torch reader")
class AttributeTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(torch.set_num_threads, torch.get_num_threads())

    def test_sparse_training_fit(self):
        classify, meta = attribute.load()
        self.assertEqual(meta["training_pairs"], 3600)
        self.assertEqual((meta["unique_capacity"], meta["unique_other"]), (1894, 1926))
        self.assertEqual(meta["training_sha256"],
                         "e8b2350903fd763a8e9474f8936777e4f637ca2fd46bb2603c4da77688c6f349")
        texts = [" ".join(tokens) for tokens, (intent, *_) in learn.examples()
                 if learn.INTENTS[intent] in ("capacity", "other")]
        self.assertEqual(classify(texts), [True, False] * 3600)
        self.assertEqual(classify([]), [])

    def test_nearest_tie_mask_and_fresh_batches(self):
        rows = [(["X", "7"], (0,)), (["Y", "7"], (1,))] * 2
        calls = []

        def encode(texts):
            calls.append(texts)
            vectors = {"x 0": [1., 0.], "y 0": [0., 1.], "z 0 0": [.5, .5]}
            return torch.tensor([vectors[t] for t in texts])

        with patch.object(learn, "examples", return_value=rows), \
                patch.object(attribute, "_encoder", return_value=encode):
            classify, meta = attribute.load("minilm")
        self.assertEqual(meta["index_rows"], 2)
        self.assertEqual(meta["index_bytes"], 16)
        for _ in range(2):
            self.assertEqual(classify(["Y 14", "Z 5 ٣", "X 321"]), [False, False, True])
        self.assertEqual(classify([]), [])
        self.assertEqual(calls, [["x 0", "y 0"]] + [["y 0", "z 0 0", "x 0"]] * 2)

    def test_require_valid_pairs(self):
        for rows in ([], [(["x"], (1,))], [(["x", "7"], (0,)), (["X", "4"], (1,))]):
            with patch.object(learn, "examples", return_value=rows), self.assertRaises(ValueError):
                attribute.load()
        with self.assertRaises(ValueError):
            attribute.load("unknown")
