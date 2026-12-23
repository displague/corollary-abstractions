"""Synthetic token addresses exercise observer history without loading model weights."""

from collections import Counter
from unittest import TestCase
from unittest.mock import Mock

from experiments.owner_replay import observer


class HistoryTests(TestCase):
    def setUp(self):
        self.panel = Mock()
        self.sparse = Mock(frequency=Counter({"told": 4, "has": 6}))
        self.start()

    def start(self, variant="linked"):
        self.reader = observer.Candidate(self.panel, self.sparse, variant)

    def fact(self, owner="Tavi", count=6, act="assert", kind="now", box=7, listener="Luro"):
        self.sparse.scores.return_value = kind, "assert"
        self.panel.return_value = observer.model.Reading(act, 4, 1, 3, box)
        return self.reader.reply(f"Kivo told {listener} {owner} has {count} glints.")

    def change(self, text, owner):
        self.sparse.scores.return_value = "other", "edit"
        self.panel.return_value = observer.model.Reading("edit", owner, 0, 0, 0)
        return self.reader.reply(text)

    def ask(self, text="Tavi glints?", kind="now"):
        self.sparse.scores.return_value = "ask_" + kind, None
        reply = self.reader.reply(text)
        if reply is None:
            self.assertIsNone(self.reader.last)
            self.assertEqual(self.reader.selected, ())
            return None
        p = self.reader.last
        self.assertEqual(reply, (p.text, p.basis))
        self.assertEqual(p.attribute, kind)
        return p.action

    def test_named_edit_preserves_source_roles_and_other_owner(self):
        self.fact()
        first = self.reader.heard
        self.fact("Luro", 8, listener="Tavi")
        second = self.reader.heard
        self.assertEqual((first.owner, first.observer, first.listener, first.box),
                         ("tavi", "kivo", "luro", "glints"))
        self.assertEqual(self.ask(), 6)
        self.assertEqual(self.ask("Luro glints?"), 8)
        before = self.reader.lines
        text = "Tell Luro to change Tavi to 9."
        self.assertIsNotNone(self.change(text, 5))
        revised, = self.reader.selected
        self.assertEqual((revised.count, revised.index, revised.act), (9, 5, "edit"))
        self.assertEqual(revised.evidence, ((1, first.text), (5, text)))
        self.assertEqual((revised.observer, revised.listener, revised.box), ("kivo", "luro", "glints"))
        self.assertEqual(before, (first, second))
        self.assertEqual(first.count, 6)
        self.assertNotIn(first, self.reader.lines)
        self.assertEqual(self.ask("TAVI glints?"), 9)
        self.assertEqual(self.reader.last.sources, (first.text, text))
        self.assertEqual(self.ask("Luro glints?"), 8)
        self.assertEqual(self.reader.selected, (second,))
        self.assertIsNone(self.ask("Tavi and Luro glints?"))

    def test_listener_or_observer_cannot_substitute_for_owner_or_box(self):
        self.fact()
        self.assertEqual(self.ask(), 6)
        for question in ("Kivo glints?", "Luro glints?", "Tavi Luro beads?", "Kivo Tavi beads?"):
            with self.subTest(question=question):
                self.assertIsNone(self.ask(question))
        for box in (None, 0, 1, 3, 4):
            with self.subTest(box=box):
                self.reader.reset()
                self.fact(box=box)
                self.assertIsNone(self.ask("Kivo Luro Tavi glints?"))

    def test_split_or_unresolved_target_never_updates_a_known_name(self):
        self.assertIsNone(self.change("Tavi 7", 1))
        self.fact()
        original = self.reader.heard
        for text, address in (("Tavi 7", None), ("Change to 7", None), ("Tavi 7", 0),
                              ("Tavi 7", 2), ("Tell Tavi Vexo has 7", 3), ("Tavi 6", 1)):
            with self.subTest(text=text, address=address):
                self.assertIsNone(self.change(text, address))
                self.assertEqual(self.reader.selected, ())
                self.assertEqual(self.ask(), 6)
                self.assertEqual(self.reader.selected, (original,))

    def test_null_address_targets_latest_observation_and_keeps_occurrences(self):
        self.fact()
        self.fact("Vexo", 8)
        source = self.reader.heard.text
        for text in ("Make it 7.", "Make it 8.", "Make it 7."):
            self.assertIsNotNone(self.change(text, 0))
        self.assertEqual(self.ask(), 6)
        self.assertEqual(self.ask("Vexo glints?"), 7)
        revised, = self.reader.selected
        self.assertEqual(revised.evidence, ((2, source), (3, "Make it 7."),
                                            (4, "Make it 8."), (5, "Make it 7.")))
        self.assertEqual(self.reader.last.sources, tuple(s for _, s in revised.evidence))
        self.assertEqual(self.reader.last.basis.count("Make it 7."), 2)

    def test_unconfirmed_claims_cannot_become_support_or_redirect_an_edit(self):
        for act in ("report", "deny", "maybe", None):
            with self.subTest(act=act):
                self.reader.reset()
                self.fact()
                self.assertIsNone(self.fact("Vexo", 8, act))
                self.assertFalse(self.reader.heard.supported)
                self.assertIsNone(self.change("Make it 9", 0))
                self.assertIsNone(self.change("Vexo 9", 1))
                self.assertEqual(self.ask(), 6)
                self.assertEqual(self.ask("Vexo glints?"), "missing")
                self.assertNotIn("8", self.reader.last.text)

    def test_conflicting_values_keep_distinct_sources_and_properties(self):
        self.fact()
        first = self.reader.heard
        self.fact(count=9, kind="limit")
        self.fact(count=3, act="deny")
        self.assertEqual(self.ask(), 6)
        self.fact(count=8)
        second = self.reader.heard
        self.assertIsNone(self.change("Tavi 4", 1))
        self.assertEqual(self.ask(), "conflict")
        self.assertEqual(self.reader.selected, (first, second))
        self.assertEqual(self.reader.last.sources, (first.text, second.text))
        self.assertEqual(self.ask(kind="limit"), 9)

    def test_displacement_changes_the_readout_without_moving_history(self):
        for variant, expected, source in (("linked", 6, 0), ("displaced", 8, 1)):
            with self.subTest(variant=variant):
                self.start(variant)
                self.fact()
                self.fact("Vexo", 8)
                history = self.reader.lines
                self.assertEqual(self.ask(), expected)
                self.assertEqual(self.reader.lines, history)
                self.assertEqual([f.owner for f in history], ["tavi", "vexo"])
                self.assertEqual(self.reader.last.sources, (history[source].text,))

    def test_comparison_readouts_are_not_applied_to_linked_history(self):
        for variant, expected in (("linked", "missing"), ("accept", 6), ("sparse", 6)):
            with self.subTest(variant=variant):
                self.start(variant)
                self.fact(act="report")
                self.assertEqual(self.ask(), expected)
        self.start("overlap")
        self.fact()
        # The overlap control can substitute the listener for the owner.
        self.assertEqual(self.ask("Luro glints?"), 6)

    def test_history_expiry_removes_the_edit_target(self):
        self.fact()
        for _ in range(7):
            self.reader.reply("")
        self.assertIsNone(self.change("Tavi 7", 1))
        self.assertIsNone(self.ask())

    def test_numeric_and_width_limits_precede_panel(self):
        for amount in ("-4", "−4", "+ 4", "1/4", "4⁄", ".4", ",4", "2.4",
                       "1 4", "1234567890123"):
            with self.subTest(amount=amount):
                self.assertIsNone(self.fact(count=amount))
                self.assertIsNone(self.reader.heard)
        self.assertIsNone(self.reader.reply("word " * (observer.learn.WIDTH - 1) + "3"))
        self.panel.assert_not_called()
        for valid in (0, 999999999999):
            self.reader.reset()
            self.fact(count=valid)
            self.assertEqual(self.ask(), valid)

    def test_bounded_evidence_then_complete_reset(self):
        self.fact(count=0)
        for n in range(1, 7):
            self.assertIsNotNone(self.change(f"Tavi {n}", 1))
        self.assertIsNone(self.change("Tavi 7", 1))
        self.assertEqual(self.ask(), 6)
        self.assertEqual(len(self.reader.last.sources), 7)
        self.assertEqual(len(self.reader.lines), 7)
        self.reader.reset()
        self.assertEqual((self.reader.index, self.reader.lines, self.reader.selected), (0, (), ()))
        self.assertIsNone(self.reader.last)
        self.assertIsNone(self.reader.heard)
        self.assertIsNone(self.reader.pending)
        self.assertIsNone(self.ask())
