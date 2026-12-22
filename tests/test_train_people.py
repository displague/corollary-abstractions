"""Synthetic generator and input checks for the matched speaker conditions in ADR 0058."""

from importlib.util import find_spec
from itertools import product
from pathlib import Path
from random import Random
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import SpeakerInput, request


NAMES = ["dema", "kelly", "morin", "runa"]
ADVERBS = ["calmly", "quietly"]


def pair(people):
    return [SpeakerInput(request(f"{prefix} says runa's ziv holds 7 pebs."), people)
            for prefix in ("kelly quietly", "quietly kelly")]


@unittest.skipUnless(find_spec("torch"), "optional speaker generator")
class PeopleTrainingTests(unittest.TestCase):
    def test_pools_use_only_training_documents_and_filter_vocabulary_and_weak_tags(self):
        import train_people as train
        archive = object()
        excluded = ["bo", "ziv", "pebs", "seven", "known", "p4t", "áda", "z"*16]
        first = [("runa", b"np"), ("kelly", b"np"), ("quietly", b"rr")] * 2
        second = ([("runa", b"np"), ("quietly", b"rr"), ("kelly", b"np"),
                   ("kelly", b"np"), ("kelly", b"nn")] +
                  [("ambiguous", b"rr")] * 3 + [("ambiguous", b"np")] +
                  [("rare", b"np")] * 2 + [(w, b"np") for w in excluded] * 3)
        held_out = [[("secret", b"np"), ("rare", b"np"), ("quietly", b"np")] * 5]
        with patch.object(train, "speech", return_value=([first, second], held_out)) as speech:
            self.assertEqual(train.pools(archive, {"known": 3}), (["kelly", "runa"], ["quietly"]))
            speech.assert_called_once_with(archive)

    def test_seeded_groups_keep_both_orders_ordinary_final_and_negative_targets(self):
        import train_people as train
        with patch.object(train, "pools", return_value=(NAMES, ADVERBS)), patch("builtins.print"):
            rows = train.examples(None, {}, groups=24)
            self.assertEqual(rows, train.examples(None, {}, groups=24))
        self.assertEqual(len(rows), 24*5)
        self.assertEqual(rows[:5], train.group(Random(27183), NAMES, ADVERBS))
        saved = set()
        for i in range(0, len(rows), 5):
            group = rows[i:i+5]
            (front, j), (swapped, k), (simple, m), (ending, n), (_, negative) = group
            self.assertEqual(negative, LIMIT)
            self.assertEqual({x.people for x, _ in group}, {front.people})
            tokens = front.turn.tokens
            speaker, modifier = tokens[j:j+2]
            self.assertIn(modifier, ADVERBS)
            self.assertNotIn(modifier, front.people)
            self.assertEqual((k, m), (j+1, j))
            self.assertEqual(swapped.turn.tokens, tokens[:j]+(modifier, speaker)+tokens[j+2:])
            self.assertEqual(simple.turn.tokens, tokens[:j+1]+tokens[j+2:])
            self.assertGreater(n, ending.turn.tokens.index("pebs"))
            for x, label in group[:4]:
                self.assertEqual(x.turn.tokens.count(speaker), 1)
                self.assertEqual(x.turn.tokens.index(speaker), label)
            saved.add(speaker in front.people)
        self.assertEqual(saved, {True, False})

    def test_invalid_pools_or_incomplete_groups_do_not_silently_shrink_the_dataset(self):
        import train_people as train
        for pools in ((NAMES[:2], ADVERBS), (NAMES, []), (NAMES, [NAMES[0]])):
            with patch.object(train, "pools", return_value=pools), self.assertRaises(ValueError):
                train.examples(None, {}, groups=1)
        with (patch.object(train, "pools", return_value=(NAMES, ADVERBS)),
              patch.object(train, "group", return_value=None), patch("builtins.print"),
              self.assertRaises(ValueError)):
            train.examples(None, {}, groups=1)

    def test_lowercase_swap_collisions_depend_on_which_inputs_are_visible(self):
        from train_people import key
        for saved, known in product((False, True), repeat=2):
            a, b = pair(frozenset(("runa", "kelly") if saved else ("runa",)))
            english = {"quietly": 4} if known else {}
            for arm, separated in (("masked", False), ("memory", saved),
                                   ("grammar", known), ("combined", saved or known)):
                with self.subTest(arm=arm, saved=saved, known=known):
                    self.assertEqual(key(a, {}, english, arm) != key(b, {}, english, arm), separated)

    def test_audit_counts_each_conflicting_input_once_without_discarding_labels(self):
        from train_people import audit
        a, b = pair(frozenset(("kelly",)))
        rows = [(a, 0), (b, 1)] * 2
        with patch("builtins.print") as report:
            audit(rows, {}, {})
        self.assertEqual(rows, [(a, 0), (b, 1)] * 2)
        for arm in ("masked", "grammar"):
            report.assert_any_call(arm, "distinct", 1, "conflicting", 1, flush=True)
        for arm in ("memory", "combined"):
            report.assert_any_call(arm, "distinct", 2, "conflicting", 0, flush=True)

    def test_tensors_preserve_conflicting_labels_and_align_people_and_english_inputs(self):
        from train_people import tensors
        a, b = pair(frozenset(("kelly", "runa")))
        negative = SpeakerInput(request("kelly brings 7 pebs."), frozenset())
        rows = [(a, 0), (b, 1), (negative, LIMIT)]
        ids, ends, caps, people, english, suffix, labels = tensors(rows, {}, {"quietly": 4}, "cpu")
        self.assertEqual(labels.tolist(), [0, 1, LIMIT])
        for field in (ids, ends, caps):
            self.assertEqual(field[0].tolist(), field[1].tolist())
        self.assertEqual(people[:, :4].tolist(), [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 0, 0]])
        self.assertFalse(people[:, 4:].any())
        # Only the English reader has a leading context token.
        self.assertEqual(english[:, :3].tolist(), [[2, 1, 4], [2, 4, 1], [2, 1, 1]])
        self.assertEqual(suffix[:, 1:].tolist(), ends.tolist())
