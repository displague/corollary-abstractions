"""Synthetic checks for slot annotations and equal training views."""

from importlib.util import find_spec
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional training stack")
class TrainingBindingTests(unittest.TestCase):
    def test_request_and_annotation_views_preserve_older_generator_streams(self):
        from train_labels import contrast
        from train_quantity_target import group
        a, b = Random(987), Random(987)
        for _ in range(30):
            earlier = group(a)
            requests = group(b, keep_requests=True)
            self.assertEqual(earlier, [t.tokens for t in requests] if requests else None)
            tokens, with_roles = contrast(a), contrast(b, annotated=True)
            self.assertEqual(tokens, [request(t).tokens for t in with_roles[0]] if with_roles else None)
        self.assertEqual(a.getstate(), b.getstate())

    def test_whole_role_addresses_and_no_all_lowercase_skip_shortcut(self):
        from train_bindings import KINDS, OWNERS, examples
        names = {p.casefold() for p in OWNERS}
        cases = list(examples(36))
        self.assertEqual(cases, list(examples(36)))
        with_caps = set()
        for t, code, slots in cases:
            if any(t.capitals):
                with_caps.add(KINDS[code])
            if code == 0:
                self.assertEqual(slots, (-1,)*5)
                continue
            name, unit, number, owner, speaker = slots
            self.assertEqual(t.quantities[0][0], number)
            self.assertIn(t.tokens[owner], names)
            self.assertEqual(unit, number+1)
            self.assertTrue(t.tokens[unit].endswith("s"))
            self.assertEqual(len({name, unit, number, owner, speaker}), 5)
            if KINDS[code] == "report":
                self.assertIn(t.tokens[speaker], names)
                self.assertNotEqual(t.tokens[owner], t.tokens[speaker])
            else:
                self.assertEqual(speaker, -1)
        self.assertEqual(with_caps, set(KINDS))
