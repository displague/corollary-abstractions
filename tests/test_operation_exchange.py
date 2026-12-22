"""Reproduce the paired lookup without Torch, benchmark downloads or checkpoints."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/"experiments"
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    import operation_exchange as lookup
    from operation_exchange_probes import PROBES
    from operation_exchange_support import SUPPORT


class ExchangeTests(unittest.TestCase):
    def test_no_names_or_questions_shared_and_no_duplicate_targets(self):
        demos, _, reference = lookup.prepare(SUPPORT)
        questions, _, names = lookup.prepare(PROBES)
        self.assertEqual((len(demos), len(questions), len(names)), (12, 24, 24))
        self.assertFalse(reference & names)
        self.assertEqual(len({t.words for t in demos+questions}), 36)
        self.assertEqual(sum(len(t.values) == 3 for t in questions), 12)
        for t, (_, _, program, answer) in zip(questions, PROBES, strict=True):
            candidates = [(1, i, j) for i, a in enumerate(t.values)
                          for j, b in enumerate(t.values) if a-b == answer]
            self.assertEqual(candidates, [program])

    def test_symbolic_memory_replays_without_access_to_partner_or_test_label(self):
        texts, swaps, _ = lookup.prepare(PROBES)
        references, _, _ = lookup.prepare(SUPPORT)
        saved = json.loads((ROOT/"results/operation_exchange.json").read_bytes())["results"]
        for mode in lookup.MODES:
            examples = []
            for text, (_, _, (op, i, j), _) in zip(references, SUPPORT, strict=True):
                addresses = (op, j, i) if mode == "reversed_demo" else (op, i, j)
                examples.append(lookup.features(text, addresses, mode))
            rows = [lookup.nearest(t, examples, mode) for t in texts]
            choices, sources, ties = zip(*rows, strict=True)
            swapped = [lookup.nearest(t, examples, mode)[0] for t in swaps]
            report = lookup.measures(PROBES, choices, swapped)
            report.update(sources=sources, tied_choices=ties)
            self.assertEqual(json.loads(json.dumps(report)), saved[mode])
        self.assertEqual(saved["links"]["changed"], 0)
        self.assertGreater(saved["links"]["both"], saved["no_tail"]["both"])
        self.assertFalse(set(saved["links"]["complete"]) & set(saved["reversed_demo"]["complete"]))

    def test_absolute_values_are_never_features(self):
        text = lookup.parse(SUPPORT[0][1])
        changed = text.update(0, 500).update(1, 999)
        for mode in lookup.MODES:
            self.assertEqual(lookup.features(text, (1, 0, 1), mode),
                             lookup.features(changed, (1, 0, 1), mode))

    def test_orientation_endpoints_and_intermediate_corruptions(self):
        record = json.loads((ROOT/"results/operation_exchange.json").read_bytes())
        scores = lookup.orientation_counts(SUPPORT, PROBES)
        self.assertEqual(len(scores), 64)
        self.assertEqual(scores[0], record["results"]["links"]["both"])
        self.assertEqual(scores[-1], record["results"]["reversed_demo"]["both"])
        self.assertEqual(scores, record["orientation_counts"])


if __name__ == "__main__":
    unittest.main()
