"""Synthetic controls and integrity checks for ordered arithmetic programs.

Before scoring I expect a count-only selector to complete no probe pairs,
and a selector that ignores word order to tie on the synthetic reversals.
No corpus, learned weights or native library are needed here.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import re
import sys
import unittest

from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    from operation_data import Controls, annotation, partition
    from operation_probes import PROBES
    from operation_program import EMPTY, INVALID, LIMIT, Op, Program, Proposal, Python, Tag, integers
    from quantity_literals import NUM, parse


class OperationDataTests(unittest.TestCase):
    def test_first_step_only_masks_values_and_canonicalizes_commutative_slots(self):
        q = "3 bins, 7 tags and 18 caps."
        for step, expected in (("18+3=21", (0, 0, 2)), ("18-3=15", (1, 2, 0)),
                               ("18*3=54", (2, 0, 2)), ("18/3=6", (3, 2, 0)),
                               ("3-18=-15", (1, 0, 2))):
            with self.subTest(step=step):
                text, target = annotation(q, f"Note 999. <<{step}>> then <<3*7=21>>")
                self.assertEqual(text, parse(q))
                self.assertEqual(text.words, (NUM, "bins", NUM, "tags", "and", NUM, "caps"))
                self.assertEqual(target, expected)

    def test_bad_first_steps_never_fall_through_to_a_valid_second_step(self):
        q = "3 bins, 0 tags and 8 caps."
        self.assertIsNone(annotation(q, "3 + 8 = 11"))
        for step in ("bad", "3+8=10", "8/3=2", "8/0=0", "3*3=9", "4+8=12", "3+8+0=11",
                     "8.0-3=5", "8+000000003=11", "-3+8=5"):
            with self.subTest(step=step):
                self.assertIsNone(annotation(q, f"<<{step}>> then <<3+8=11>>"))
        self.assertEqual(annotation(q, "<<0/8=0>>")[1], (3, 1, 2))

    def test_ambiguous_or_unsupported_mentions_are_excluded(self):
        for q in ("3 and 8 and 3", "3 and 8 and 8", "3.5 and 8", "3% and 8",
                  "3 and -8", "3/8", "3 and 8 and 100000000", "3 8 " + "1 " * 9):
            with self.subTest(question=q):
                self.assertIsNone(annotation(q, "<<3+8=11>>"))

    def test_split_groups_by_masked_words_and_excludes_conflicts_and_overlap(self):
        rows = [
            ("3 beads and 18 beads", "<<18-3=15>>"),
            ("4 BEADS and 20 beads!", "<<20-4=16>>"),
            ("5 pigments and 35 pigments", "<<35/5=7>>"),
            ("7 pins and 8 pins", "<<7+8=15>>"),
            ("2 pins and 9 pins", "<<9-2=7>>"),
            ("4 anchors and 3 anchors", "<<4*3=12>>"),
            ("4 bars and 4 bars", "<<4+4=8>>"),
        ]
        excluded = {parse("9 anchors and 5 anchors").words}
        train, held, stats = partition(rows, excluded)
        self.assertEqual(train, [(parse(rows[0][0]), (1, 1, 0))])
        self.assertEqual(held, [(parse(rows[2][0]), (3, 1, 0))])
        for key, value in dict(read=7, eligible=6, groups=4, overlap=1, conflicts=1).items():
            self.assertEqual(stats[key], value, key)
        for name, operations, reverse in (("train", [0, 1, 0, 0], [1, 0]),
                                          ("held", [0, 0, 0, 1], [0, 1])):
            self.assertEqual(stats[name]["total"], 1)
            self.assertEqual(stats[name]["operations"], operations)
            self.assertEqual(stats[name]["reverse"], reverse)
        self.assertEqual(partition(rows, excluded), (train, held, stats))
        # A different first representative changes its payload hash, never its bucket.
        other, same, changed = partition(rows[::-1], excluded)
        self.assertEqual(other, [(parse(rows[1][0]), (1, 1, 0))])
        self.assertEqual(same, held)
        self.assertNotEqual(changed["train"]["sha256"], stats["train"]["sha256"])
        self.assertEqual(changed["held"], stats["held"])

    def test_controls_tie_on_reordered_words_and_ignore_wrong_arity_neighbors(self):
        forward, backward, add = (1, 0, 1), (1, 1, 0), (0, 0, 1)
        a = parse("End 8 start 3. What was the gain?")
        b = parse("Start 3 end 8. What was the gain?")
        controls = Controls([(a, forward), (b, backward), (parse("8 amber 7 9"), (3, 0, 2)),
                             (parse("8 green 3"), add), (parse("8 blue 3"), add)])
        self.assertNotIn(NUM, controls.idf)
        self.assertEqual(controls.mode(a), add)
        self.assertEqual(controls.vector(a), controls.vector(b))
        self.assertEqual(controls.bag(a), forward)
        self.assertEqual(controls.bag(b), forward)
        self.assertEqual(controls.bag(parse("11 blue 9")), add)
        self.assertEqual(controls.bag(parse("8 amber 7")), add)
        self.assertEqual(controls.bag(parse("7 8 9 10")), (2, 0, 1))
        self.assertEqual(Controls([(b, backward), (a, forward)]).mode(a), forward)


class OperationProgramTests(unittest.TestCase):
    def test_integer_abi_and_exact_arithmetic_boundaries(self):
        self.assertTrue(integers(-(2**63), 0, 2**63 - 1))
        for bad in (False, 2.0, "2", None, -(2**63) - 1, 2**63, 2**64 + 1):
            for args in ((bad, 1, 2), (1, bad, 2), (1, 2, bad)):
                with self.subTest(args=args):
                    self.assertFalse(integers(*args))
                    self.assertEqual(Python.calculate(*args), INVALID)
                    self.assertEqual(Python.transition(*args), INVALID)
        self.assertEqual(Python.calculate(0, LIMIT, LIMIT), 2 * LIMIT)
        self.assertEqual(Python.calculate(2, LIMIT, LIMIT), LIMIT**2)
        self.assertEqual(Python.calculate(1, 0, LIMIT), -LIMIT)
        for args in ((-1, 4, 3), (4, 4, 3), (0, -1, 4), (2, 3, LIMIT+1),
                     (3, 8, 3), (3, 0, 0)):
            self.assertEqual(Python.calculate(*args), INVALID, args)

    def test_program_rejects_invalid_addresses_and_noncanonical_operations(self):
        for choice in ((0, 1, 0), (2, 2, 1), (1, 0, 0), (3, -1, 0), (3, 10, 0),
                       (4, 0, 1), (True, 0, 1), (1, True, 2), (1, 1, 2.0)):
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                Program.decode(choice)
        program = Program(Op.DIVIDE, 1, 0)
        for values in ((4,), (2,) * 11):
            with self.assertRaises(ValueError):
                program.execute(values, Python)
        self.assertIsNone(program.execute((0, 8), Python))
        self.assertIsNone(program.execute((3, 8), Python))
        self.assertEqual(program.execute((4, 0), Python), 0)
        self.assertEqual(Program.decode((1, 9, 0)).execute(tuple(range(10)), Python), 9)

    def test_inspection_keeps_token_offsets_distinct_from_mentions(self):
        text = parse("Try 2 trays of 8 blue and 31 red.")
        program = Program.decode((1, 2, 1))
        self.assertEqual(program.inspect(text), {
            "operation": "subtract",
            "operands": [dict(mention=2, token=7, value=31, following_word="red"),
                         dict(mention=1, token=4, value=8, following_word="blue")],
        })
        self.assertEqual(program.execute(text.values, Python), 23)
        with self.assertRaises(ValueError):
            program.inspect(parse("8 blue and 31 red"))

    def test_reports_and_hypotheses_cannot_install_or_replace_assertions(self):
        for old in (EMPTY, 0, LIMIT):
            self.assertEqual(Proposal(Tag.ASSERTION, 6, "We have 6").apply(old, Python), 6)
            self.assertEqual(Proposal(Tag.REPORT, 8, "I have 8", "Ari").apply(old, Python), old)
            self.assertEqual(Proposal(Tag.HYPOTHESIS, 7, "Suppose 7").apply(old, Python), old)
        for proposal in (Proposal(Tag.REPORT, 1, "Source"), Proposal(Tag.REPORT, 1, "Source", " "),
                         Proposal(Tag.ASSERTION, 1, " "), Proposal(Tag.HYPOTHESIS, 1, "If", "Ari"),
                         Proposal(Tag.ASSERTION, EMPTY, "Erase"),
                         Proposal(Tag.REPORT, LIMIT+1, "S", "Ari"),
                         Proposal(0, 1, "Source")):
            with self.subTest(proposal=proposal), self.assertRaises(ValueError):
                proposal.apply(2, Python)
        for args in ((3, 0, 1), (0, EMPTY-1, 1), (1, LIMIT+1, 0)):
            self.assertEqual(Python.transition(*args), INVALID, args)


class OperationProbeTests(unittest.TestCase):
    def test_each_answer_has_exactly_one_program_even_with_distractors(self):
        for pair, question, choice, answer in PROBES:
            with self.subTest(pair=pair, choice=choice):
                values = parse(question).values
                self.assertEqual(values, tuple(map(int, re.findall(r"\d+", question))))
                self.assertEqual(len(set(values)), len(values))
                self.assertTrue(all(values))
                self.assertIs(type(answer), int)
                self.assertNotIn(answer, values)
                # Independent arithmetic oracle, including fractional distractor ratios.
                hits = []
                for i, j in permutations(range(len(values)), 2):
                    a, b = values[i], values[j]
                    for op, result in enumerate((a+b, a-b, a*b, Fraction(a, b))):
                        if (i < j or op in (1, 3)) and result == answer:
                            hits.append((op, i, j))
                self.assertEqual(hits, [choice])
                self.assertEqual(Program.decode(choice).execute(values, Python), answer)

    def test_balanced_matched_pairs_defeat_every_count_only_selector(self):
        pairs = defaultdict(list)
        for pair, question, choice, _ in PROBES:
            pairs[pair].append((parse(question).values, choice))
        self.assertEqual(len(pairs), 16)
        self.assertEqual(len({parse(q).words for _, q, _, _ in PROBES}), 32)
        self.assertEqual(Counter(p[0] for _, _, p, _ in PROBES), {op: 8 for op in range(4)})
        self.assertEqual(Counter(len(parse(q).values) for _, q, _, _ in PROBES),
                         {n: 8 for n in range(2, 6)})
        self.assertEqual(sum(p == (2, 0, 1) for _, _, p, _ in PROBES), 2)
        for pair, rows in pairs.items():
            with self.subTest(pair=pair):
                (values, (op, i, j)), (other, choice) = rows
                if op in (1, 3):
                    self.assertCountEqual(values, other)
                    self.assertEqual(choice, (op, j, i))
                else:
                    self.assertEqual(values, other)
                    self.assertEqual(choice, (2-op, i, j))


if __name__ == "__main__":
    unittest.main()
