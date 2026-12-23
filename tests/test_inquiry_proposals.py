"""Independent synthetic cases for frozen raw inquiry proposals."""
from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from inquiry_proposals import Adapter, ARMS, Message, fit, native


LIBRARY = os.environ.get('INQUIRY_TEST_DLL')


class ProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not LIBRARY or not (Path(__file__).resolve().parents[1]/'experiments/results/inquiry-controlled').is_dir():
            raise unittest.SkipTest('Explicit trusted native library and retained inquiry checkpoints required')
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        cls.rust = Adapter(LIBRARY)
        cls.ref = Adapter()

    def message(self, address, text):
        return Message(address, tuple(fit.tokens(text)))

    def examples(self):
        sources = [
            self.message('source-a', 'Olivem says that Parnok has 31 balls and 17 cubes.'),
            self.message('source-b', 'Paticu says that Parnok has 31 balls and 17 cubes.'),
            self.message('source-c', 'Imagine Parnok has 2 circles and 5 squares.'),
            self.message('source-d', 'Do Parnok and Paticu own 2 circles?'),
        ]
        queries = [self.message('query-a', 'According to Olivem, how many?'),
                   self.message('query-b', 'According to Paticu, how many?'),
                   self.message('query-c', 'How many shapes?')]
        for source in sources:
            for query in queries:
                yield source, query
        for n in (1, 31, 94):
            yield Message('s-boundary', ('?',) * n), Message('q-boundary', ('?',) * (95 - n))

    @torch.inference_mode()
    def test_exact_torch_reference_and_native_parity(self):
        signs = {arm: set() for arm in ARMS}
        max_error = 0.
        for source, query in self.examples():
            actual = self.rust.evidence(source, query)
            expect = self.ref.evidence(source, query)
            self.assertEqual(tuple((r.arm, r.seed) for r in actual),
                             tuple((arm, seed) for arm in ARMS for seed in fit.SEEDS))
            for i, (a, b) in enumerate(zip(actual, expect, strict=True)):
                words, _ = fit.prepared(source.tokens, query.tokens, self.ref.common, a.arm)
                model = self.ref.models[a.arm][i % 3]
                x = fit.reader.inputs([words], model.vocab, model.blind)
                full = tuple(model(x)[0][0].tolist())
                self.assertEqual(full, b.logits)
                self.assertEqual(a.checkpoint_sha256, b.checkpoint_sha256)
                self.assertEqual(len(a.checkpoint_sha256), 64)
                self.assertEqual(tuple(t.address for t in a.source),
                                 tuple((source.address, j) for j in range(len(source.tokens))))
                self.assertEqual(tuple(t.address for t in a.query),
                                 tuple((query.address, j) for j in range(len(query.tokens))))
                self.assertEqual(tuple(t.original for t in a.source), source.tokens)
                self.assertEqual(tuple(t.original for t in a.query), query.tokens)
                self.assertEqual(tuple(t.prepared for t in a.source) + (fit.BOUNDARY,) +
                                 tuple(t.prepared for t in a.query), words)
                ids = tuple(t.vocab_id for t in a.source) + (a.boundary_id,) + tuple(t.vocab_id for t in a.query)
                self.assertEqual(ids + (0,) * (fit.reader.WIDTH - len(ids)), tuple(x[0].tolist()))
                error = max(abs(u-v) for u, v in zip(full, a.logits, strict=True))
                max_error = max(max_error, error)
                self.assertLessEqual(error, native.native.TOLERANCE)
                self.assertEqual(a.logits[1] > a.logits[0], full[1] > full[0])
                self.assertEqual(a.backend, 'rust')
                self.assertEqual(b.backend, 'torch')
                signs[a.arm].add(full[1] > full[0])
            for adapter, records in ((self.rust, actual), (self.ref, expect)):
                for arm in ARMS:
                    panel = adapter.panels[arm]
                    words, _ = fit.prepared(source.tokens, query.tokens, adapter.common, arm)
                    self.assertEqual(panel(words), [p.logits[1] > p.logits[0] for p in records if p.arm == arm])
        self.assertEqual(signs, {arm: {True, False} for arm in ARMS})
        print('Maximum synthetic native logit error:', max_error)

    def test_addresses_and_projection_under_renaming(self):
        source = self.message('source', 'Olivem has 31 and 17 balls.')
        query = self.message('query', 'Olivem asked')
        changed = self.message('query', 'Paticu asked')
        left, right = self.ref.evidence(source, query), self.ref.evidence(source, changed)
        self.assertEqual(left[0].query[0].address, right[0].query[0].address)
        self.assertNotEqual(left[0].query[0].original, right[0].query[0].original)
        self.assertNotEqual(left[0].query[0].prepared, right[0].query[0].prepared)
        self.assertEqual(left[3].query[0].prepared, right[3].query[0].prepared)
        self.assertEqual(left[0].source[2].original, '31')

    def test_atomic_fallback_and_invalid_inputs(self):
        source, query = next(iter(self.examples()))
        expect = self.ref.evidence(source, query)
        for arm in ARMS:
            panel = self.rust.panels[arm]
            n = len(source.tokens) + len(query.tokens) + 1
            for fault in ('status', 'tie'):
                score = native.Scores()
                score.status = int(fault == 'status')
                score.length = n
                score.good[0][:] = [19., 0.]
                before = panel.fallbacks
                with patch.object(panel, '_call', return_value=score) as call:
                    actual = self.rust.evidence(source, query)
                call.assert_called_once()
                self.assertEqual(panel.fallbacks, before + 1)
                for a, b in zip(actual, expect, strict=True):
                    if a.arm == arm:
                        self.assertEqual(a.backend, 'torch')
                        self.assertEqual(a.logits, b.logits)
        counters = tuple(panel.calls for panel in self.rust.panels.values())
        for bad in (None, Message('', ('?',)), Message('s', ()),
                    Message('s', ('?',) * 96), Message('s', (None,)), Message('s', 'abc')):
            self.assertEqual(self.rust.evidence(bad, query), ())
            self.assertEqual(self.rust.evidence(source, bad), ())
        self.assertEqual(tuple(panel.calls for panel in self.rust.panels.values()), counters)


if __name__ == '__main__':
    unittest.main()
