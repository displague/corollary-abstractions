"""ADR 0070 paired generator checks. No fitted readers or evaluation inputs."""

from collections import Counter
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional measurement scope examples")
class ScopeExamplesTests(unittest.TestCase):
    def test_deterministic_groups_have_matched_label_budgets(self):
        from scope_examples import pairs
        rows = list(pairs(n=8))
        self.assertEqual(rows, list(pairs(n=8)))
        self.assertEqual(len(rows), 8*12)
        for start in range(0, len(rows), 12):
            group = rows[start:start+12]
            self.assertEqual(Counter(a[1] for a, _ in group), {0: 4, 1: 4, 2: 1, 3: 1, 4: 1, 5: 1})
            for a, b in group:
                self.assertEqual(a[1], b[1])
                if a[1] in (0, 1):
                    self.assertEqual(a, b)
                if a[1] == 0:
                    self.assertEqual(a[2], (-1,)*5)

    def roles(self, turn, kind, positions):
        self.assertEqual(len(positions), 5)
        active = positions if kind == 5 else positions[:4]
        self.assertTrue(all(type(i) is int and 0 <= i < len(turn.tokens) for i in active))
        self.assertEqual(len(set(active)), len(active))
        words = tuple(turn.tokens[i] for i in active)
        self.assertEqual(len(set(words)), len(words))
        _, unit, number, owner, speaker = positions
        self.assertEqual(turn.quantities, ((number, int(turn.tokens[number])),))
        self.assertTrue(turn.tokens[unit].endswith("s"))
        self.assertTrue(turn.capitals[owner])
        if kind == 5:
            self.assertTrue(turn.capitals[speaker])
        else:
            self.assertEqual(speaker, -1)
        return words

    def test_role_words_survive_reordering_and_positions_track_the_moved_speaker(self):
        from scope_examples import pairs
        moved = Counter()
        for a, b in pairs(n=16):
            left, kind, old = a
            right, _, new = b
            self.assertLessEqual(len(left.tokens), LIMIT)
            self.assertCountEqual(left.tokens, right.tokens)
            if kind == 0:
                continue
            self.assertEqual(self.roles(*a), self.roles(*b))
            if kind == 1:
                continue
            # Move one intact phrase past the owner, leaving any earlier
            # background sentence and the measurement itself untouched.
            tokens = left.tokens
            start = max((i+1 for i in range(old[3]) if tokens[i] == "."), default=0)
            width = old[3]-new[3]
            self.assertGreater(width, 0)
            self.assertEqual(old[2], new[2])
            phrase = tokens[start:start+width]
            self.assertTrue(any(tokens[:start]+tokens[start+width:i]+phrase+tokens[i:] == right.tokens
                                for i in range(old[3]+1, old[2]+1)))
            if kind == 5:
                self.assertLess(old[4], old[3])
                self.assertLess(new[3], new[4])
            moved[kind] += 1
        self.assertEqual(moved, dict.fromkeys((2, 3, 4, 5), 16))

    def test_small_encoded_arrays_match_direct_and_skip_rows_and_report_collisions(self):
        from scope_examples import arrays
        sets = arrays({"capacity": 3}, {"count": 4}, n=4)
        x, y, _ = sets["passage"]
        u, v, _ = sets["measurement"]
        self.assertEqual(x.shape, (48, LIMIT, 6))
        self.assertEqual(y.shape, (48, 6))
        self.assertTrue((y[:, 0] == v[:, 0]).all())
        same = y[:, 0] <= 1
        self.assertTrue((x[same] == u[same]).all() and (y[same] == v[same]).all())
        for features, targets, audit in sets.values():
            labels = {}
            for row, target in zip(features, targets, strict=True):
                labels.setdefault(row.tobytes(), set()).add(tuple(target))
            self.assertEqual(audit["distinct"], len(labels))
            self.assertEqual(audit["conflicts"], sum(len(values) > 1 for values in labels.values()))
            self.assertEqual(audit["counts"], [16, 16, 4, 4, 4, 4])
