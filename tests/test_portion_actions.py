"""Check ownership supervision, complete votes and atomic session updates offline."""
from collections import Counter
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "portion readers require Torch")
class PortionActionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import portion_chat
            import portion_lessons
            import quantity_literals
            cls.chat = portion_chat
            cls.fit = portion_chat.fit
            cls.lessons = portion_lessons
            cls.literals = quantity_literals

    def test_reader_hides_values_and_unit_names_but_preserves_addresses(self):
        tokens = self.fit.tokens
        seq = tokens("For 17 canoes use a dozen paddles.", "Canoes", "PADDLES")
        self.assertEqual(seq, ("for", "<num>", "<source>", "use", "a", "<num>", "<output>"))
        self.assertEqual(seq, tokens("For 3 flurbs use a 92 trills.", "flurbs", "trills"))
        self.assertNotEqual(seq, tokens("For 3 trills use a 92 flurbs.", "flurbs", "trills"))
        self.assertFalse(tokens("For 3 flurbs", "flurbs", "Flurbs"))
        self.assertFalse(tokens("a "*(self.fit.WIDTH+1), "flurbs", "trills"))

    def test_person_control_erases_only_speaker_and_listener(self):
        f = self.fit
        a = f.tokens("I keep 2 rods and you take 3.", "rods", "caps")
        b = f.tokens("You keep 2 rods and I take 3.", "rods", "caps")
        vocab = {w: i for i, w in enumerate(sorted(set(a) | {"<person>"}), 2)}
        original = f.encode(a, vocab, "ordered")
        self.assertNotEqual(original, f.encode(b, vocab, "ordered"))
        hidden = f.encode(a, vocab, "blind")
        self.assertEqual(hidden, f.encode(b, vocab, "blind"))
        self.assertEqual([i for i in range(f.WIDTH) if original[i] != hidden[i]], [0, 5])
        self.assertEqual(hidden[0], vocab["<person>"])
        self.assertEqual(hidden[len(a):], [0]*(f.WIDTH-len(a)))

    def test_lessons_balance_both_roles_and_keep_identical_control_labels(self):
        f = self.fit
        vocab, rows, digest = f.examples()
        materials = list(self.lessons.lessons())
        self.assertEqual(digest, f.digest(materials))
        actions, owners, pairs = Counter(), Counter(), Counter()
        for (seq, action, roles), (_, _, _, label, links) in zip(rows, materials, strict=True):
            self.assertEqual(f.ACTIONS[action], label)
            self.assertEqual(len(roles), f.WIDTH)
            tagged = [i for i, r in enumerate(roles) if r != -100]
            self.assertEqual(tagged, [i for i, w in enumerate(seq) if w == self.chat.NUM])
            self.assertEqual(tuple(f.LINKS[roles[i]] for i in tagged), links)
            actions[label] += 1
            owners.update(links)
            pair = tuple(k for k in links if k in self.chat.PEOPLE)
            if len(pair) == 2:
                pairs[pair] += 1
        self.assertEqual(set(actions), set(f.ACTIONS))
        self.assertEqual(set(owners), set(f.LINKS))
        self.assertEqual(actions["ask_user"], actions["ask_assistant"])
        self.assertEqual(owners["user"], owners["assistant"])
        self.assertGreaterEqual(pairs.total(), 300)
        self.assertEqual(pairs["user", "assistant"], pairs["assistant", "user"])
        ordered, full = f.data(vocab, rows, "ordered")
        blind, control = f.data(vocab, rows, "blind")
        self.assertGreater(control["forced"], full["forced"])
        self.assertLess(control["distinct"], full["distinct"])
        for original, hidden in zip(ordered[1:], blind[1:], strict=True):
            self.assertTrue(f.torch.equal(original, hidden))

    def test_majority_requires_agreement_on_the_entire_decision(self):
        c, f = self.chat, self.fit
        seq = f.tokens("3 for me and 8 for you", "flurbs", "trills")

        def voter(action, first, second):
            scores = f.torch.zeros(1, len(f.ACTIONS))
            roles = f.torch.zeros(1, f.WIDTH, len(f.LINKS))
            scores[0, f.ACTIONS.index(action)] = 1
            for i, owner in ((0, first), (4, second)):
                if owner is not None:
                    roles[0, i, f.LINKS.index(owner)] = 1
            return Mock(vocab={}, return_value=(scores, roles))

        both = voter("allocate", "user", "assistant")
        first = voter("allocate", "user", "ignore")
        second = voter("allocate", "ignore", "assistant")
        # Both per-number majorities would vote for the pair. Only one model did.
        self.assertEqual(c.Panel("ordered", (both, first, second))(seq), c.Decision("unclear"))
        other = voter("revise", "user", "assistant")
        self.assertEqual(c.Panel("ordered", (both, first, other))(seq), c.Decision("unclear"))
        tied = voter("allocate", "user", None)
        self.assertEqual(c.Panel("ordered", (both, first, tied))(seq), c.Decision("unclear"))
        agree = voter("allocate", "user", "assistant")
        self.assertEqual(c.Panel("ordered", (both, tied, agree))(seq),
                         c.Decision("allocate", ("user", "assistant")))

    def test_single_owner_revision_and_atomic_replacement(self):
        c = self.chat
        one = c.Decision("allocate", ("ignore", "assistant"))
        shares, focus = c.update(one, (30, 8), 12, {}, None, 1)
        self.assertEqual((shares, focus), ({"assistant": c.Share(8, 1, 1)}, "assistant"))
        revise = c.Decision("revise", ("focus", "ignore"))
        smaller, focus = c.update(revise, (7, 8), 12, shares, focus, 2)
        self.assertEqual((smaller, focus), ({"assistant": c.Share(7, 2, 0)}, "assistant"))
        self.assertEqual(shares["assistant"].amount, 8)
        both = c.Decision("allocate", ("user", "assistant"))
        # Applying the first write alone would temporarily exceed the whole.
        split, focus = c.update(both, (9, 3), 12, smaller, focus, 3)
        self.assertEqual(split, {"user": c.Share(9, 3, 0), "assistant": c.Share(3, 3, 1)})
        self.assertIsNone(focus)
        self.assertIsNone(c.update(revise, (4, 9), 12, split, focus, 4))

    def test_bad_updates_leave_previous_shares_intact(self):
        c = self.chat
        original = {"user": c.Share(3, 1, 0), "assistant": c.Share(5, 2, 0)}
        for action, links, values in (
                ("allocate", ("user",), (8,)),  # exceeds capacity with the unchanged owner
                ("allocate", ("assistant", "user"), (6, 7)),
                ("allocate", ("assistant", "assistant"), (2, 3)),
                ("allocate", ("user", "assistant"), (2, -1)),
                ("allocate", ("user", "assistant"), (2,)),
                ("allocate", ("focus",), (4,)),
                ("allocate", ("ignore",), (2,)),
                ("revise", ("user",), (4,)),
                ("revise", ("focus", "focus"), (1, 2)),
                ("pass", ("user",), (2,))):
            with self.subTest(action=action, links=links, values=values):
                before = original.copy()
                self.assertIsNone(c.update(c.Decision(action, links), values, 12, original, "user", 3))
                self.assertEqual(original, before)

    def test_query_focus_drives_the_next_revision_without_changing_the_whole(self):
        c = self.chat
        p = self.literals.Problem(c.parse("12 panels need 5 clips per 4 panels"), ("rate", 0, 1, 2), 1)
        original = SimpleNamespace(problem=p, source="panels", output="clips")
        panel = Mock(side_effect=[c.Decision("allocate", ("user", "assistant")),
                                  c.Decision("ask_assistant"), c.Decision("revise", ("focus",)),
                                  c.Decision("ask_user"), c.Decision("ask_whole")])
        session = SimpleNamespace(local=False, policy=SimpleNamespace(panel=panel), path={})
        chat = c.Portions(original, session)
        trial = object.__new__(c.Trial)
        trial.problems = chat
        self.enterContext(patch.object(c.asking_chat.Trial, "reply", side_effect=chat.reply))
        trial.reply("4 panels for me and 6 for you.")
        self.assertIsNone(chat.focus)
        self.assertIn("15/2 clips", trial.reply("How many clips for yours?")[0])
        self.assertEqual(chat.focus, "assistant")
        trial.reply("Make that 8.")
        self.assertEqual(chat.shares, {"user": c.Share(4, 1, 0), "assistant": c.Share(8, 3, 0)})
        self.assertIn("5 clips", trial.reply("How many for mine?")[0])
        self.assertIn("15 clips", trial.reply("How many in all?")[0])
        self.assertIs(original.problem, p)
