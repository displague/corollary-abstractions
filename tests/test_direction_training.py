"""ADR 0077. Compare synthetic examples without loading a model or fitting one."""

from collections import Counter
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from qualifier_examples import KINDS, PEOPLE


def measurement(turn):
    boundary = turn.tokens.index(".")+1
    first = turn.quantities[0][0] < boundary
    span = slice(None, boundary) if first else slice(boundary, None)
    return first, turn.tokens[span], turn.capitals[span]


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional direction training")
class DirectionTrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import direction_training
        cls.module = direction_training
        cls.n = 64  # Four full cycles of direction, sentence position and retained groups.
        cls.before = list(direction_training.linked.rows(cls.n))
        cls.after = list(direction_training.rows(cls.n))

    def test_only_the_selected_direct_and_report_examples_change(self):
        self.assertEqual(self.after, list(self.module.rows(self.n)))
        self.assertEqual(len(self.after), self.n*12)
        changes = Counter()
        for index, (old, new) in enumerate(zip(self.before, self.after, strict=True)):
            group, slot = divmod(index, 12)
            self.assertEqual(old[1], new[1])
            if group % 8 < 2 and slot in (6, 7):
                self.assertNotEqual(old, new)
                changes[KINDS[new[1]]] += 1
            else:
                self.assertEqual(old, new)
        self.assertEqual(changes, {"direct": self.n//4, "report": self.n//4})

    def test_relocated_addresses_retain_the_original_measurement_and_source(self):
        for old, new in zip(self.before, self.after, strict=True):
            if old == new:
                continue
            original, _, prior = old
            turn, _, positions = new
            self.assertLessEqual(len(turn.tokens), LIMIT)
            self.assertEqual(len(turn.tokens), len(turn.capitals))
            self.assertEqual(turn.tokens.count("."), 2)
            self.assertEqual(measurement(turn), measurement(original))
            self.assertEqual(turn.quantities, ((positions[2], original.quantities[0][1]),))
            for i, j in zip(prior, positions, strict=True):
                if i == -1:
                    self.assertEqual(j, -1)
                else:
                    self.assertTrue(0 <= j < len(turn.tokens))
                    self.assertEqual(turn.tokens[j], original.tokens[i])
                    self.assertEqual(turn.capitals[j], original.capitals[i])

    def test_same_people_and_order_on_both_sides_with_balanced_source_positions(self):
        people = {p.casefold() for p in PEOPLE}
        counts = Counter()
        for group in range(self.n):
            if group % 8 >= 2:
                continue
            start = group*12+6
            names = []
            for turn, label, roles in self.after[start:start+2]:
                owner = turn.tokens[roles[3]]
                candidates = [i for i, w in enumerate(turn.tokens) if w in people and i != roles[3]]
                self.assertEqual(len(candidates), 2)
                names.append([turn.tokens[i] for i in candidates])
                self.assertEqual(len({owner, *names[-1]}), 3)
                boundary = turn.tokens.index(".")
                first = roles[2] < boundary
                self.assertTrue(all((i < boundary) != first for i in candidates))
                if KINDS[label] == "direct":
                    self.assertEqual(roles[4], -1)
                else:
                    self.assertEqual(KINDS[label], "report")
                    source = candidates.index(roles[4])
                    self.assertEqual(source, (group//8) % 2)
                    counts[first, source] += 1
            self.assertEqual(names[0], names[1])
        self.assertEqual(counts, {(first, source): self.n//16 for first in (True, False) for source in (0, 1)})

    def test_encoded_targets_match_every_training_row(self):
        linked = self.module.linked
        n = self.n
        _, targets, audit = linked.arrays({}, {}, n, source=self.module.rows)
        self.assertEqual(audit["counts"], [2*n, 4*n, n, n, n, n, 2*n])
        self.assertEqual(targets.tolist(), [[label, *roles] for _, label, roles in self.after])

    def test_conflicts_block_training_before_any_write_or_fit(self):
        linked = self.module.linked
        reference = SimpleNamespace(vocab={}, english={})
        with (patch.object(Path, "exists", return_value=False),
              patch.object(Path, "mkdir", side_effect=AssertionError),
              patch.object(linked.reader, "build", return_value=(reference, "parent")),
              patch.object(linked, "arrays", return_value=(None, None, dict(conflicts=1))) as arrays,
              patch.object(linked, "fit", side_effect=AssertionError),
              self.assertRaisesRegex(ValueError, "Conflicting training labels")):
            linked.train("cpu", version=linked.DIRECTION, source=self.module.rows)
        arrays.assert_called_once_with({}, {}, source=self.module.rows)

    def test_direction_and_linked_checkpoints_have_separate_paths_and_identifiers(self):
        linked = self.module.linked
        root = Path("synthetic")
        for seed in linked.reader.SEEDS:
            old = linked.path(root, seed)
            new = linked.path(root, seed, linked.DIRECTION)
            self.assertNotEqual(old.parent, new.parent)
            previous = linked.metadata(seed, "parent", "digest")
            current = linked.metadata(seed, "parent", "digest", linked.DIRECTION)
            self.assertNotEqual(previous["training"], current["training"])
            self.assertEqual(current, dict(previous, training=linked.DIRECTION))
