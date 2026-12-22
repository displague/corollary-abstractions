"""ADR 0076. Check the paired training intervention without fitting a reader."""

from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))

from concepts import LIMIT
from qualifier_examples import KINDS, PEOPLE, examples


def measurement(turn):
    """Find the sentence by punctuation, independent of the training crop."""
    boundary = turn.tokens.index(".") + 1
    first = turn.quantities[0][0] < boundary
    span = slice(None, boundary) if first else slice(boundary, None)
    return first, turn.tokens[span], turn.capitals[span]


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional linked readers")
class LinkedClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import linked_claims
        cls.linked = linked_claims
        cls.n = 32
        cls.baseline = list(examples(cls.n))
        cls.rows = list(linked_claims.rows(cls.n))

    def test_deterministic_balanced_groups_preserve_all_unrelated_rows(self):
        self.assertEqual(self.rows, list(self.linked.rows(self.n)))
        self.assertEqual(len(self.rows), 12*self.n)
        from train_amount import fit
        self.assertIs(self.linked.fit, fit)
        changes = Counter()
        for i, (row, old) in enumerate(zip(self.rows, self.baseline, strict=True)):
            group, slot = divmod(i, 12)
            self.assertEqual(row[1], old[1])
            if group % 4 >= 2 or slot >= 8:
                self.assertEqual(row, old)
            else:
                self.assertNotEqual(row, old)
                changes[measurement(row[0])[0], KINDS[row[1]]] += 1
        for first in (False, True):
            for kind in ("direct", "deny", "uncertain", "assume", "report"):
                self.assertEqual(changes[first, kind], self.n if kind == "direct" else self.n//4)

    def test_all_eight_readings_share_the_original_fact_and_addresses(self):
        for start in range(0, len(self.rows), 12):
            if start//12 % 4 >= 2:
                continue
            original, _, roles = self.baseline[start]
            fact = measurement(original)
            terms = tuple(original.tokens[p] for p in roles[:-1])
            for turn, _, positions in self.rows[start:start+8]:
                self.assertEqual(len(turn.tokens), len(turn.capitals))
                self.assertLessEqual(len(turn.tokens), LIMIT)
                self.assertEqual(turn.tokens.count("."), 2)
                self.assertEqual(turn.tokens[-1], ".")
                self.assertEqual(turn.quantities, ((positions[2], original.quantities[0][1]),))
                self.assertEqual(measurement(turn), fact)
                self.assertTrue(all(0 <= p < len(turn.tokens) for p in positions[:-1]))
                self.assertEqual(tuple(turn.tokens[p] for p in positions[:-1]), terms)
                self.assertEqual(positions[1], positions[2]+1)

    def test_both_names_survive_but_only_the_report_names_a_speaker(self):
        people = {p.casefold() for p in PEOPLE}
        evidence = {"evidence", "information", "records", "notes", "data"}
        impersonal = set()
        for start in range(0, len(self.rows), 12):
            if start//12 % 4 >= 2:
                continue
            report, _, pos = self.baseline[start+7]
            owner, speaker = report.tokens[pos[3]], report.tokens[pos[4]]
            self.assertNotEqual(owner, speaker)
            for slot, (turn, label, roles) in enumerate(self.rows[start:start+8]):
                names = [w for w in turn.tokens if w in people]
                self.assertCountEqual(names, [owner, speaker] if slot >= 6 else [owner])
                self.assertEqual(turn.tokens[roles[3]], owner)
                if KINDS[label] == "report":
                    self.assertEqual(roles[4], turn.tokens.index(speaker))
                    self.assertTrue(turn.capitals[roles[4]])
                    boundary = turn.tokens.index(".")
                    self.assertNotEqual(roles[2] < boundary, roles[4] < boundary)
                else:
                    self.assertEqual(roles[4], -1)
                if evidence.intersection(turn.tokens):
                    impersonal.add(KINDS[label])
                    self.assertEqual(roles[4], -1)
        self.assertIn("direct", impersonal)
        self.assertIn("uncertain", impersonal)

    def test_attention_arrays_mask_the_amount_and_count_conflicting_labels(self):
        import numpy as np
        n = 8
        x, y, audit = self.linked.arrays({}, {}, n)
        self.assertEqual(x.shape, (12*n, LIMIT, 7))
        self.assertEqual(y.shape, (12*n, 6))
        self.assertEqual(audit["counts"], [16, 32, 8, 8, 8, 8, 16])
        self.assertEqual(audit["digest"], sha256(x.tobytes()+y.tobytes()).hexdigest())
        targets = defaultdict(set)
        for features, target, (turn, label, roles) in zip(x, y, self.rows[:12*n], strict=True):
            self.assertEqual(tuple(target), (label, *roles))
            self.assertEqual(np.flatnonzero(features[:, 0] == 2).tolist(), [turn.quantities[0][0]])
            self.assertEqual(np.count_nonzero(features[:, 0]), len(turn.tokens))
            targets[features.tobytes()].add(tuple(target))
        self.assertEqual(audit["distinct"], len(targets))
        self.assertEqual(audit["conflicts"], sum(len(v) > 1 for v in targets.values()))

    def test_previous_attention_checkpoints_are_separate_and_cannot_be_loaded_as_linked(self):
        import torch
        module = self.linked
        root = Path("synthetic")
        for seed in (11, 23, 47):
            old = module.reader.path(root, "attention", seed)
            new = module.path(root, seed)
            self.assertNotEqual(old.parent, new.parent)
            self.assertEqual(new.name, old.name)
            prior = module.reader.metadata("attention", seed, "parent", "data")
            self.assertEqual(module.metadata(seed, "parent", "data"), dict(prior, training="linked-1"))
            with (patch.object(module.reader, "build", return_value=(None, "parent")) as build,
                  patch.object(torch, "load", return_value=dict(prior, state={})) as read):
                with self.assertRaisesRegex(ValueError, "Different linked reader"):
                    module.load(root, seed, "data")
                build.assert_called_once_with(root, "attention", seed)
                read.assert_called_once_with(new, weights_only=True, map_location="cpu")
        with self.assertRaises(ValueError):
            module.path(root, 7)

    def test_one_existing_linked_checkpoint_blocks_the_entire_fit(self):
        module = self.linked
        last = module.path(module.DIRECTORY.parent, 47)
        with (patch.object(Path, "exists", autospec=True, side_effect=lambda p: p == last),
              patch.object(module.reader, "build", side_effect=AssertionError("Loaded an encoder")),
              patch.object(module, "fit") as fit):
            with self.assertRaises(FileExistsError):
                module.train("cpu")
            fit.assert_not_called()
