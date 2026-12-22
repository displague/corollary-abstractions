"""Independent small oracles and rejection boundaries for the Python reference."""

from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    from formal_expression import evaluate


class FormalExpressionTests(unittest.TestCase):
    def reject(self, *requests):
        for raw in requests:
            with self.subTest(raw=raw):
                self.assertIsNone(evaluate(raw))

    def test_signed_arithmetic_and_exact_quotient_oracle(self):
        for a, b in product(range(-5, 6), repeat=2):
            self.assertEqual(evaluate(f"{a}+{b}"), str(a+b))
            self.assertEqual(evaluate(f"{a}-{b}"), str(a-b))
            self.assertEqual(evaluate(f"{a}*{b}"), str(a*b))
            ratio = Fraction(a, b) if b else None
            expected = str(ratio) if ratio is not None and ratio.denominator == 1 else None
            self.assertEqual(evaluate(f"{a}/{b}"), expected, (a, b))

    def test_precedence_groups_and_binary_left_association(self):
        for a, b, c in product(range(-2, 3), repeat=3):
            self.assertEqual(evaluate(f"{a}-{b}*{c}"), str(a-b*c))
            self.assertEqual(evaluate(f"({a}-{b})*{c}"), str((a-b)*c))
            self.assertEqual(evaluate(f"{a}-{b}-{c}"), str(a-b-c))
        self.assertEqual(evaluate("48/4/3"), "4")
        self.assertEqual(evaluate("24/3*2"), "16")
        self.assertEqual(evaluate("2*-+-(-5+2)"), "-6")
        self.assertEqual(evaluate("+--0"), "0")
        self.reject("3/2*2", "1/(2-2)", "0/0", "0*(1/2)", "-3/-2")

    def test_boolean_truth_tables(self):
        for a, b, c in product((True, False), repeat=3):
            self.assertEqual(evaluate(f"not {a} or {b} and {c}"), str(not a or b and c))
            self.assertEqual(evaluate(f"not ({a} or {b}) and {c}"), str(not (a or b) and c))
            self.assertEqual(evaluate(f"{a} and not not {b} or {c}"), str(a and b or c))
        self.assertEqual(evaluate("NoT(tRuE)Or(FALSE aNd TrUe)?"), "False")

    def test_strict_types_even_on_irrelevant_branches(self):
        self.reject("+false", "-true", "true+1", "0*false", "false/true", "false-true",
                    "true or 1", "false and 0", "not 1", "1 and 1", "0 or true",
                    "true or (1/0)", "false and (3/2)", "true or (not 3)",
                    "false and (true or 2)", "true or missing")

    def test_atoms_require_a_suffix_or_operator(self):
        self.reject("true", "FaLsE", "((true))", "000", " (42) ", "(((1)))")
        for suffix in ("?", "=", " is", "\tIS"):
            self.assertEqual(evaluate(f" \t0000012{suffix} \t"), "12")
            self.assertEqual(evaluate(f"(FALSE){suffix}"), "False")
            self.assertEqual(evaluate(f"6+7{suffix}"), "13")
        self.assertEqual(evaluate("-8"), "-8")
        self.assertEqual(evaluate("((+4))"), "4")
        self.assertEqual(evaluate("not false"), "True")
        self.reject("?", "=", "is", "3==", "1+1??", "true is ?", "2 ? =", "(1?)", "5=3")

    def test_entire_ascii_request_and_maximal_words(self):
        self.reject("", "\t ", "2\n+3", "3+4\r", "\r\n1+1", "\v1+2", "1+2\f", "1+\x002",
                    "1\u00a0+2", "\u0661+2", "2\u22121", "2+3!", "3.0+4", "4//2",
                    "1_0+5", "2**3", "2^3", "True && False", "compute 1+2", "1+2 please",
                    "trueandfalse?", "1is", "noTtrue", "1and2", "true1?", "1e3+2", "x(3)",
                    "1 + 2 # ignored", "1;2", "sum(2,3)", "1 + '2'")

    def test_incomplete_or_adjacent_terms(self):
        self.reject("()", "( )?", "1+", "(+)", "*2", "2*/3", "1+()", "1 2?", "5(3)",
                    "(2)3", "(2)(3)", "1+2)", "(1+2", "1+(2*)", "((1)+)",
                    "not", "and true", "true false?", "true not false", "true or ()",
                    "true or", "false (not true)", "true and or false", "not()")

    def test_every_intermediate_is_bounded(self):
        self.assertEqual(evaluate("000000000000?"), "0")
        self.assertEqual(evaluate("999999999999?"), "999999999999")
        boundary = "(999999999999+1)*1000"
        self.assertEqual(evaluate(boundary), "1000000000000000")
        self.assertEqual(evaluate("-" + boundary), "-1000000000000000")
        self.reject("1000000000000?", "0000000000000+1", boundary+"+1", "-"+boundary+"-1",
                    boundary+"+1-1", "999999999999*1001/1001", "0*(999999999999*999999999999)")

    def test_raw_and_token_budgets_include_different_parts(self):
        raw = "not " * 255 + "true"
        self.assertEqual(len(raw), 1024)
        self.assertEqual(evaluate(raw), "False")
        self.reject(raw+" ", raw+"?")
        for suffix in ("", "=", "?", " is"):
            self.assertEqual(evaluate("-"*255+"1"+suffix), "-1")
            self.reject("-"*256+"1"+suffix)
        self.assertEqual(evaluate("("*127+"-1"+")"*127+"?"), "-1")
        self.reject("("*128+"1"+")"*128+"?")


if __name__ == "__main__":
    unittest.main()
