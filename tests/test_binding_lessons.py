"""Synthetic training-data checks independent of models and external data."""
from collections import Counter, defaultdict
from itertools import permutations
import unittest

from experiments.binding_lessons import pairs
from experiments.event_roles import tokens
from experiments.operation_program import Op, Program, Python
from experiments.quantity_literals import parse


class BindingLessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(pairs())

    def test_repeatable_budget_and_coverage_for_authentic_replacements(self):
        self.assertEqual(self.rows, list(pairs()))
        self.assertEqual(len(self.rows), 1440)
        counts = Counter()
        layouts = set()
        for pair in self.rows:
            for body, _, (op, i, j) in pair:
                n = len(parse(body).values)
                counts[n, op] += 1
                layouts.add((n, op, i, j))
        self.assertEqual(counts, {(n, op): count for n in (3, 4)
                                  for op, count in enumerate((576, 432, 216, 216))})
        expected = {(n, int(op), i, j) for n in (3, 4) for op in Op
                    for i, j in permutations(range(n), 2)
                    if i < j or op in (Op.SUBTRACT, Op.DIVIDE)}
        self.assertEqual(layouts, expected)

    def test_changed_pair_on_same_facts_with_distinct_executable_answers(self):
        seen = set()
        for (body, query, key), (other, alternative, second) in self.rows:
            text = parse(body)
            self.assertEqual(body, other)
            self.assertNotEqual(query, alternative)
            self.assertNotIn(text.words, seen)
            seen.add(text.words)
            self.assertEqual(len(set(text.values)), len(text.values))
            self.assertEqual(key[0], second[0])
            self.assertNotEqual(set(key[1:]), set(second[1:]))
            answers = [Program.decode(k).execute(text.values, Python) for k in (key, second)]
            for answer in answers:
                self.assertIsNotNone(answer)
                self.assertGreater(answer, 0)
            self.assertNotEqual(*answers)

    def test_requests_fit_reader_and_echo_only_a_selected_operand(self):
        echoes = changed_only_by_echo = 0
        for pair in self.rows:
            masked = []
            for body, question, (_, i, j) in pair:
                a, b = tokens(body), tokens(question)
                self.assertTrue(a and b)
                self.assertLessEqual(len(a+b), 96)
                amounts = parse(body).values
                self.assertEqual(tuple(int(t) for t in a if t.isdigit()), amounts)
                repeated = tuple(int(t) for t in b if t.isdigit())
                self.assertEqual(parse(body+" "+question).values, amounts+repeated)
                if repeated:
                    self.assertEqual(len(repeated), 1)
                    self.assertIn(repeated[0], (amounts[i], amounts[j]))
                    echoes += 1
                masked.append(tuple("#" if t.isdigit() else t for t in b))
            changed_only_by_echo += masked[0] == masked[1]
        self.assertGreaterEqual(echoes, 300)
        self.assertGreater(changed_only_by_echo, 0)

    def test_repetition_preserves_ordered_labels_and_removes_source_conflicts(self):
        paired, repeated = [], []
        for a, b in zip(self.rows[::2], self.rows[1::2], strict=True):
            paired.extend((*a, *b))
            repeated.extend((a[0], b[1], a[0], b[1]))

        def layout(rows):
            return [(len(parse(body).values), k) for body, _, k in rows]

        def hidden_minimum(rows):
            by_source = defaultdict(Counter)
            for body, _, key in rows:
                by_source[parse(body).words][tuple(sorted(key[1:]))] += 1
            return sum(c.total()-max(c.values()) for c in by_source.values())

        self.assertEqual(layout(paired), layout(repeated))
        self.assertEqual(Counter(r[0] for r in paired), Counter(r[0] for r in repeated))
        self.assertEqual(hidden_minimum(paired), 1440)
        self.assertEqual(hidden_minimum(repeated), 0)
