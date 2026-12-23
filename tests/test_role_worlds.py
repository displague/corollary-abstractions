"""Test synthetic supervision, including the question-blind and order-blind ceilings."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
import sys
import unittest

from experiments import role_worlds as worlds
from experiments.operation_program import Program, Python


# The generator samples these identifiers without overlap within a scene.
# This audits its own output only. It is never called by a reader.
IDENTIFIERS = re.compile(r"\b(?:" + "|".join(map(re.escape, (
    *worlds.PEOPLE, *worlds.PLACES, *worlds.DAYS, *worlds.ITEMS))) + r")\b")


class RoleWorlds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = worlds.rows()

    def test_seed_and_partial_cycles(self):
        self.assertEqual(len(self.data), 3600)
        self.assertEqual(sha256(json.dumps(self.data).encode()).hexdigest(),
                         "12ba87b8b78b5133638dae1edce66b5358a6db21cdc8b6cb9151428e90a55aeb")
        self.assertEqual(worlds.rows(count=0), [])
        self.assertEqual(len(worlds.rows(count=19)), 76)
        self.assertEqual(worlds.rows(7, 19), worlds.rows(7, 19))
        self.assertNotEqual(worlds.rows(7, 19), worlds.rows(8, 19))
        for n in (False, -1, 7.2):
            with self.assertRaises(ValueError):
                worlds.rows(count=n)

    def test_masked_inputs_and_execution(self):
        # The production experiment modules also run as standalone scripts.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
        try:
            from requested_program import prepare
        finally:
            sys.path.pop(0)
        seen = {}
        counts = Counter()
        sizes = set()
        for raw, choice in self.data:
            sample = prepare(raw)
            self.assertIsNotNone(sample, raw)
            text, boundary = sample
            self.assertGreater(boundary, max(text.positions))
            self.assertEqual(seen.setdefault(text.words, choice), choice, raw)
            sizes.add(len(text.values))
            if choice is None:
                counts["missing"] += 1
                continue
            value = Program.decode(choice).execute(text.values, Python)
            self.assertIs(type(value), int, raw)
            self.assertNotEqual(value, 0)
            counts[choice[0]] += 1
            counts["negative"] += value < 0
        self.assertEqual(sizes, {2, 3, 4})
        self.assertEqual(len(seen), 3596)
        self.assertEqual(counts, {0: 900, 1: 1200, 2: 300, 3: 600,
                                  "negative": 600, "missing": 600})

    def test_addresses_follow_identifiers_even_when_the_number_repeats(self):
        repeated = 0
        for raw, choice in self.data:
            body, question = raw.rsplit(". ", 1)
            clauses = [s for s in body.split(". ") if re.search(r"\d", s)]
            observed = [set(IDENTIFIERS.findall(s)) for s in clauses]
            wanted = set(IDENTIFIERS.findall(question))
            if choice is None:
                self.assertTrue(wanted - set.union(*observed), raw)
                continue
            _, left, right = choice
            self.assertTrue(wanted <= observed[left] | observed[right], raw)
            self.assertTrue(wanted & observed[left] and wanted & observed[right], raw)
            repeated += len(set(re.findall(r"\d+", body))) < len(clauses)
        self.assertGreater(repeated, 0)

    def test_signed_direction_before_shuffle(self):
        # Independently trace the order of the identities in each request.
        # E.g. "deduct A from B" addresses B first, "A minus B" addresses A.
        second_minus_first = {1, 2, 5, 6, 7, 9, 10}
        for family in range(worlds.SIGNED):
            facts, requests = worlds._signed(Random(173), family)
            a, b = (set(IDENTIFIERS.findall(s)) for s in facts[:2])
            exclusive = (a-b, b-a)
            for question, (op, i, j) in requests[:2]:
                self.assertEqual(op, worlds.SUB)
                order = [index for name in IDENTIFIERS.findall(question)
                         for index, labels in enumerate(exclusive) if name in labels]
                if family in second_minus_first:
                    order.reverse()
                self.assertEqual(order, [i, j], question)

    def test_same_facts_and_same_bag_can_require_different_answers(self):
        pairs = 0
        for k in range(0, len(self.data), 4):
            group = self.data[k:k+4]
            self.assertEqual(len({raw.rsplit(". ", 1)[0] for raw, _ in group}), 1)
            self.assertEqual(len({p for _, p in group}), 4)
            if all(p is not None for _, p in group):
                continue
            (q, a), (r, b) = [(raw, p) for raw, p in group if p and p[0] == worlds.SUB]
            self.assertEqual(Counter(re.findall(r"\w+", q.casefold())),
                             Counter(re.findall(r"\w+", r.casefold())))
            self.assertEqual(a[1:], b[:0:-1])
            pairs += 1
        self.assertEqual(pairs, 600)


if __name__ == "__main__":
    unittest.main()
