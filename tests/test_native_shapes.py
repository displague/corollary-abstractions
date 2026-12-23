"""Bounded, corpus-free checks against the original shape enumerator."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments import native_shapes as native
from experiments import native_shape_trial as search
from experiments import native_write_trial as trial
from experiments import write_order_shadow as order
from experiments.write_path_probe import CASES

match = native.match


def slot(name):
    return ("slot", name)


def num(value):
    return ("num", value)


def branch(kind, head, *children):
    return (kind, head, children)


class NativeShapeTests(unittest.TestCase):
    def test_unchanged_coverage_cannot_conceal_a_changed_winner(self):
        path = Path(search.__file__).with_name("results") / "native_shape_trial.json"
        records = json.loads(path.read_bytes())
        for key in ("full", "pilot"):
            row = records[key]
            search.check_search(row, key == "full")
            with self.assertRaisesRegex(ValueError, "Historical search"):
                search.check_search(dict(row, sha256="0" * 64), key == "full")
            row["worker"]["single"] -= 1
            with self.assertRaisesRegex(ValueError, "Coverage"):
                search.check_search(row, key == "full")

    def assert_reference(self, tree, calls=None):
        heads = match.COMMUTATIVE_CALL_HEADS if calls is None else calls
        expected = match._shape_arrangements(tree, heads)
        count, request = native.plan(tree, calls)
        self.assertEqual(count, len(expected))
        self.assertEqual(count, match._arrangement_count(tree, heads))
        self.assertIsInstance(request, bytes)
        self.assertTrue(request.startswith(f"v1 {count} ".encode("ascii")))
        self.assertTrue(request.endswith(b"\n"))
        request.decode("ascii")
        self.assertNotIn(b"\n", request[:-1])
        for rank, candidate in enumerate(expected):
            # repr distinguishes literal types and signed zero, which tuple
            # equality alone would conflate.
            with self.subTest(rank=rank, tree=tree):
                self.assertEqual(repr(native.arrange(tree, rank, calls)), repr(candidate))
        winner = min(expected, key=match.render_skeleton)
        self.assertEqual(repr(native.python_search(tree, calls)), repr(winner))
        self.assertEqual(repr(match.shape_resort(tree, calls)), repr(winner))

    def test_small_enumerations(self):
        a, b, c = map(slot, "abc")
        op = lambda *xs: branch("op", "+", *xs)
        cases = [
            a, num(-0.0), branch("call", "空"),
            op(c, a, b), op(a, a, b),
            branch("rel", "=", a, b),
            branch("rel", "<", a, b),
            branch("rel", "=", op(b, a), op(c, a)),
            op(op(b, a), op(c, b)),
            branch("call", "Σ🦊", op(b, a), op(c, a), a),
            branch("op", "-", op(b, a), op(c, b)),
        ]
        for tree in cases:
            with self.subTest(tree=tree):
                self.assert_reference(tree)

    def test_explicit_call_settings(self):
        tree = branch("call", "JOIN", slot("b"), slot("a"))
        self.assert_reference(tree, set())
        self.assert_reference(tree, {"JOIN"})
        self.assertEqual(native.plan(tree, set())[0], 1)
        self.assertEqual(native.plan(tree, {"JOIN"})[0], 2)

    def test_literal_types_and_rendering_ties(self):
        # Both 1 and 1.0 format identically. Their permutations must preserve
        # the original literal types and the earliest minimum.
        tree = branch("op", "+", num(1.0), num(1), num(-0.0), num(0.0))
        self.assert_reference(tree)
        tied = branch("op", "+", num(1.0), num(1))
        self.assertEqual(repr(native.python_search(tied)), repr(tied))

    def test_lexical_order_of_two_digit_slots(self):
        # Ordered prefix assigns eleven indices before the commutative tail.
        prefix = tuple(slot(str(i)) for i in range(11))
        tail = branch("op", "+", slot("9"), slot("10"), slot("1"))
        self.assert_reference(branch("call", "prefix", *prefix, tail), set())

    def test_response_must_reproduce_the_selected_tree(self):
        tree = branch("rel", "=", slot("a"), slot("b"))
        count, request = native.plan(tree)
        self.assertEqual(request, b"v1 2 r3d:2 s0 s1\n")
        hex_value = match.render_skeleton(tree).encode().hex().encode()
        good = b"v1 2 0 " + hex_value + b"\n"
        self.assertIs(native.decode(tree, set(), count, good), tree)
        for bad in (b"", good[:-1], good + b"\n", good.replace(b"v1", b"v2"),
                    good.replace(b" 2 ", b" 3 "), good.replace(b" 0 ", b" -1 "),
                    good.replace(b" 0 ", b" 2 "), good.replace(b" 0 ", b" 00 "),
                    good.replace(hex_value, b"00")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                native.decode(tree, set(), count, bad)

    def test_request_preserves_repeated_slots_without_spelling(self):
        tree = branch("op", "+", slot("secret"), slot("other"), slot("secret"))
        self.assertEqual(native.plan(tree), (6, b"v1 6 o2b:3 s0 s1 s0\n"))
        for rank in (-1, False, 6):
            with self.assertRaises(ValueError):
                native.arrange(tree, rank)
        with self.assertRaises(ValueError):
            native.plan(branch("call", "a" * 32768, slot("x")))
        with self.assertRaises(ValueError):
            native.plan(branch("call", "f", *(slot("s") for _ in range(512))))

    def test_over_budget_returns_same_object(self):
        tree = branch("op", "+", *(slot(str(i)) for i in range(8)))
        self.assertGreater(match._arrangement_count(tree, set()), 4096)
        self.assertIs(native.python_search(tree, set()), tree)
        self.assertIs(native.NativeSearch()(tree, set()), tree)
        with self.assertRaises(ValueError):
            native.plan(tree)
        self.assertIs(match.shape_resort(tree, set()), tree)


class NativeWriteTrialTests(unittest.TestCase):
    def test_exclusive_clock_counts_nested_calls(self):
        clock = trial.Clock()
        leaf = clock.wrap("leaf", lambda value: value)
        middle = clock.wrap("middle", lambda: leaf(2))
        outer = clock.wrap("outer", lambda: middle() + leaf(3))
        with patch.object(trial, "perf_counter_ns", side_effect=[0, 3, 4, 7, 11, 14, 17, 25]):
            self.assertEqual(outer(), 5)
        self.assertEqual(clock.calls, {"leaf": 2, "middle": 1, "outer": 1})
        self.assertEqual(clock.times, {"leaf": 6, "middle": 5, "outer": 14})
        self.assertEqual(clock.nested, [])

    def test_exclusive_clock_unwinds_after_exception(self):
        clock = trial.Clock()

        def fail():
            raise OSError("synthetic failure")

        inner = clock.wrap("inner", fail)
        outer = clock.wrap("outer", inner)
        with patch.object(trial, "perf_counter_ns", side_effect=[0, 2, 5, 8, 9, 12]):
            with self.assertRaisesRegex(OSError, "synthetic failure"):
                outer()
            self.assertEqual(clock.nested, [])
            self.assertEqual(clock.wrap("next", lambda: 7)(), 7)
        self.assertEqual(clock.calls, {"inner": 1, "outer": 1, "next": 1})
        self.assertEqual(clock.times, {"inner": 3, "outer": 5, "next": 3})
        self.assertEqual(clock.nested, [])

    def receipt_pair(self):
        # Retain the public roster and matcher trace. All receipt and report
        # hashes are synthetic; no saved forward replay is needed.
        path = Path(trial.__file__).with_name("results") / "write_settings.json"
        reference = json.loads(path.read_text(encoding="utf-8"))
        rows = list(reference["trace"])
        receipts = {name: [] for name in rows}
        event = dict(name="a" * 64, payload="b" * 64, readback="b" * 64,
                     accepted=False, injected=False, raised=None)
        for name in CASES:
            receipts[name].append(dict(event))
        receipts[CASES[1]].append(dict(event))
        receipts[order.ROLLBACK] = [dict(event, injected=True),
                                    dict(event, injected=True, accepted=True,
                                         raised="OSError", readback=None)]
        receipts[CASES[-1]].extend(dict(event) for _ in range(135 - sum(map(len, receipts.values()))))
        reference.update(order="forward", rows=rows, checkout_sha256="e" * 64,
                         execution_sha256=order.digest(rows), receipts=receipts,
                         receipt_calls=sum(map(len, receipts.values())),
                         report_hashes={name: ["f" * 64] * events.count("report")
                                        for name, events in reference["trace"].items()})
        actual = deepcopy(reference)
        for name in CASES:
            self.change_path(actual["receipts"][name][0])
        return reference, actual

    @staticmethod
    def change_path(event):
        event.update(name="c" * 64, payload="d" * 64, readback="d" * 64)

    def test_receipt_comparison_accepts_only_known_path_contrast(self):
        reference, actual = self.receipt_pair()
        self.assertEqual(sorted(trial.check_against(order, reference, actual)), sorted(CASES))
        actual["receipts"][CASES[0]][0] = dict(reference["receipts"][CASES[0]][0])
        with self.assertRaisesRegex(ValueError, "Changed path contrast"):
            trial.check_against(order, reference, actual)

    def test_receipt_comparison_rejects_invalid_changes(self):
        for case, index, updates, error in (
            (CASES[0], 0, {"name": "a" * 64}, "Unexpected receipt change"),
            (CASES[0], 0, {"accepted": True}, "Unexpected receipt change"),
            (CASES[1], 1, {"name": "c" * 64, "payload": "d" * 64,
                           "readback": "d" * 64}, "Unexpected receipt change"),
            (order.ROLLBACK, 0, {"name": "c" * 64}, "Unexpected receipt change"),
            (CASES[0], 0, {"readback": None}, "readback"),
            (order.ROLLBACK, 1, {"raised": None}, "injected error"),
        ):
            reference, actual = self.receipt_pair()
            actual["receipts"][case][index].update(updates)
            with self.subTest(case=case, index=index, updates=updates):
                with self.assertRaisesRegex(ValueError, error):
                    trial.check_against(order, reference, actual)

    def test_receipt_comparison_rejects_missing_events_and_evidence(self):
        pair = self.receipt_pair()
        for row in pair:
            row["receipts"][CASES[-1]].pop()
            row["receipt_calls"] -= 1
        with self.assertRaisesRegex(ValueError, "Incomplete receipt roster"):
            trial.check_against(order, *pair)
        reference, actual = self.receipt_pair()
        actual["receipts"][CASES[1]].pop()
        actual["receipt_calls"] -= 1
        with self.assertRaises(ValueError):
            trial.check_against(order, reference, actual)
        reference, actual = self.receipt_pair()
        reference["receipts"][CASES[0]][0]["readback"] = None
        with self.assertRaisesRegex(ValueError, "readback"):
            trial.check_against(order, reference, actual)
        reference, actual = self.receipt_pair()
        actual["checkout_sha256"] = "9" * 64
        with self.assertRaisesRegex(ValueError, "Changed checkout_sha256"):
            trial.check_against(order, reference, actual)


if __name__ == "__main__":
    unittest.main()
