"""Synthetic observation controls. No DLL, model weights or licensed data needed."""
import ctypes as c
import json
from pathlib import Path
from random import Random
import unittest
from unittest.mock import patch

from experiments import observation_native as links


def emulate(rows, n, split):
    if rows is None or not rows[0][0]:
        return links.Links(status=1)
    out = links.Links(length=n)
    for i in range(split):
        a = rows[i]
        for j in range(split, n):
            b = rows[j]
            if a[0] in b[:4] or b[0] in a[:4] or (set(a[4:]) & set(b[4:])) - {0}:
                out.flags[i] = out.flags[j] = 1
    return out


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.forms = {"saw": frozenset(("see", "saw", "other")), "seen": frozenset(("see",)),
                      "sawn": frozenset(("saw",))}
        lib = self.enterContext(patch.object(c, "CDLL")).return_value
        self.call = lib.corollary_observation_links_v1
        self.call.side_effect = emulate
        self.fast = links.qualify(__file__, self.forms)

    def test_symmetry_duplicates_punctuation_and_no_transitive_links(self):
        self.assertEqual(c.sizeof(links.Rows), 1344)
        self.assertEqual(c.sizeof(links.Links), 104)
        for left, right, flags in [
                (("sawn", "saw"), ("seen",), [0, 1, 1]),
                (("stamps",), ("stamped",), [0, 0]),
                (("?", "?", "10", "11"), ("!", "10", "?"), [1, 1, 1, 0, 0, 1, 1]),
                (("fly", "farming", "died"), ("flies", "farm", "die"), [1]*6),
                (("a"*600,), ("a"*600,), [1, 1]),
                (("x",)*95, ("x",), [1]*96)]:
            for method in (links.python, self.fast):
                self.assertEqual(method(left+right, len(left), self.forms), flags)
                reverse = flags[len(left):]+flags[:len(left)]
                self.assertEqual(method(right+left, len(right), self.forms), reverse)
        self.assertEqual(self.fast.fallbacks, 0)

    def test_set_and_packed_results_against_pairwise(self):
        table = ("saw", "seen", "sawn", "die", "dies", "dying", "?", "9", "!", "catch", "catches")
        for seed in (17, 29, 43):
            rng = Random(seed)
            for n in (2, 5, 17, 39, 96):
                pair = (tuple(rng.choices(table, k=n)), rng.randrange(1, n), self.forms)
                expected = links._reference(*pair)
                for method in (links.python, self.fast):
                    self.assertEqual(method(*pair), expected)
        self.assertEqual((self.fast.calls, self.fast.fallbacks), (15, 0))

    def test_no_invalid_input_crosses_the_boundary(self):
        terms = ("a", "b")
        self.call.reset_mock()
        for pair in [(terms, i) for i in (0, 2, -1, True, 1.5)] + [
                (list(terms), 1), (("x",)*97, 1), (("A", "a"), 1), (("ą", "a"), 1),
                (("", "b"), 1), (("x"*601, "x"), 1), ((1, "x"), 1)]:
            for method in (links.python, self.fast):
                with self.assertRaises(ValueError):
                    method(*pair, self.forms)
        self.call.assert_not_called()

    def test_qualification_fails_closed(self):
        with self.assertRaises(ValueError):
            links.qualify(__file__, {"too": frozenset("abcd")})
        self.call.side_effect = lambda *args: links.Links()
        with self.assertRaisesRegex(ValueError, "Accepted invalid"):
            links.qualify(__file__, self.forms)
        self.call.side_effect = lambda rows, n, s: (
            links.Links(length=n) if rows is not None and rows[0][0] else links.Links(status=1))
        with self.assertRaisesRegex(ValueError, "Changed observation"):
            links.qualify(__file__, self.forms)

    def test_retry_on_malformed_native_output_or_changed_lexicon(self):
        faults = [OSError(), c.ArgumentError(), None, links.Links(length=2, status=1),
                  links.Links(length=1)]
        for index, value in ((1, 2), (2, 1), (95, 1), (0, 1)):
            bad = links.Links(length=2)
            bad.flags[index] = value
            faults.append(bad)
        self.call.side_effect = iter(faults)
        terms = ("saw", "seen")
        for _ in faults:
            self.assertEqual(self.fast(terms, 1, self.forms), [1, 1])
        self.assertEqual(self.fast(terms, 1, {}), [0, 0])
        self.assertEqual(self.fast.calls, len(faults)+1)
        self.assertEqual(self.fast.fallbacks, self.fast.calls)

    def test_bounded_spelling_cache_and_namespace_reset(self):
        with patch.object(links, "CAPACITY", 4):
            original = self.fast.words
            for terms in (("left", "right"), ("x", "y"), ("left", "z")):
                self.assertEqual(self.fast(terms, 1, self.forms), [0, 0])
                self.assertLessEqual(len(self.fast.words), 4)
                self.assertLessEqual(len(self.fast.words.ids), 28)
            self.assertIsNot(self.fast.words, original)
        self.assertEqual(links._regular_forms.cache_info().maxsize, links.CAPACITY)
        self.assertEqual(self.fast.fallbacks, 0)


class TimingReportTests(unittest.TestCase):
    def test_both_opened_writers_and_full_width_controls(self):
        report = Path(links.__file__).with_name("results")/"observation_native.json"
        data = json.loads(report.read_bytes())
        self.assertEqual(data["writers"], links._WRITERS)
        self.assertEqual(set(data["results"]), {*links._WRITERS, "diverse", "repeated"})
        for name, pairs in links._cases():
            row = data["results"][name]
            self.assertEqual(row["pairs"], 24)
            self.assertEqual(row["tokens"], sum(len(w) for w, _ in pairs))
            self.assertEqual(row["native_calls"], len(pairs)*(1+3*data["warm_repeats"]))
            self.assertEqual((row["retries"], row["mismatches"]), (0, 0))
            self.assertGreater(row["nonzero"], 0)
            self.assertGreater(row["changed_without_inflection"], 0)
            self.assertEqual(len(row["warm_rounds"]), 3)
            for trial in [row["initial"], *row["warm_rounds"]]:
                self.assertEqual(set(trial), {"python", "native"})
                for timing in trial.values():
                    self.assertGreaterEqual(timing["p95_us"], timing["median_us"])
