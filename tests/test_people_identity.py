"""ADR 0149. Synthetic examples only, with supplied votes and no fitted models.

Predict that swapping repeated unseen names defeats both the old unknown-token
view and the collapsed control. Ordered pointers should preserve the distinction
and a later query should select the stored spelling even when its slot changes.
"""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "people readers require Torch")
class PeopleIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = patch.object(sys, "path", [str(ROOT), *sys.path])
        paths.start()
        cls.addClassCleanup(paths.stop)
        import people_chat
        import portion_chat
        cls.chat, cls.fit = people_chat, people_chat.fit
        cls.share = portion_chat.Share

    def setUp(self):
        # No EWT archive or process-wide cache changes.
        self.common = self.fit.common
        self.enterContext(patch.object(self.fit, "common", return_value=frozenset({"for", "how"})))

    def tokens(self, raw, arm="ordered"):
        return self.fit.anonymize(raw, "trays", "pins", arm)

    def test_common_filter_uses_repeated_training_words_except_proper_nouns(self):
        rows = [[("For", "", "ADP"), ("Vexa", "", "PROPN"), ("once", "", "ADV")],
                [("for", "", "ADP"), ("Vexa", "", "PROPN")]]
        with patch.object(self.fit.mention_ewt, "_sentences", return_value=rows) as sentences:
            self.assertEqual(self.common.__wrapped__(), {"for"})
            sentences.assert_called_once_with("train")
        text = "For Vexa, 12 Trays and a Dozen Pins."
        seq, names = self.tokens(text)
        self.assertEqual(names, ("vexa",))
        self.assertEqual(seq, ("for", "<name0>", "<num>", "<source>", "and", "a", "<num>", "<output>"))
        case, names = self.tokens(text, "case")
        self.assertEqual(names, ("for", "vexa"))
        self.assertEqual(case, ("<name0>", "<name1>", *seq[2:]))

    def test_previous_and_collapsed_inputs_cannot_distinguish_a_reversal(self):
        f = self.fit
        left = "Vexa and Nuro, 3 for Vexa and 5 for Nuro."
        right = "Vexa and Nuro, 3 for Nuro and 5 for Vexa."
        prior = f.prior
        vocab = {"and": 2, "for": 3, "<num>": 4}
        old = [prior.encode(prior.tokens(s, "trays", "pins"), vocab, "ordered")
               for s in (left, right)]
        self.assertEqual(old[0], old[1])
        self.assertEqual(old[0][:10], [1, 2, 1, 4, 3, 1, 2, 4, 3, 1])
        self.assertEqual(self.tokens(left, "collapsed"), self.tokens(right, "collapsed"))
        seq, names = self.tokens(left)
        reversed_seq, same = self.tokens(right)
        self.assertEqual(names, same)
        self.assertEqual(names, ("vexa", "nuro"))
        self.assertEqual([i for i, (a, b) in enumerate(zip(seq, reversed_seq, strict=True))
                          if a != b], [5, 9])
        renamed, others = self.tokens("Jovi and Ulna, 20 for Jovi and 17 for Ulna.")
        self.assertEqual(seq, renamed)
        self.assertNotEqual(names, others)
        self.assertTrue(set(seq).isdisjoint(names))
        # The same supervised pair forces one wrong label after slot collapse.
        vocab.update({slot: i for i, slot in enumerate(f.SLOTS, 5)})
        pair = [(left, ("Vexa", "Nuro")), (right, ("Nuro", "Vexa"))]
        for arm, expected in (("ordered", 0), ("collapsed", 1)):
            rows = [f.encode((s, "trays", "pins", "allocate", owners), arm) for s, owners in pair]
            _, summary = prior.data(vocab, rows, "ordered")
            self.assertEqual(summary["forced"], expected)

    def test_labels_follow_literal_positions_even_under_token_collapse(self):
        f = self.fit
        raw = "Vexa and Nuro saw 8 trays, 3 for Nuro, 5 for Vexa."
        row = raw, "trays", "pins", "allocate", ("ignore", "nuro", "VEXA")
        for arm in f.ARMS:
            with self.subTest(arm=arm):
                seq, action, roles = f.encode(row, arm)
                self.assertEqual(f.ACTIONS[action], "allocate")
                expected = [-100]*f.WIDTH
                for i, label in ((4, "ignore"), (6, "<name1>"), (9, "<name0>")):
                    self.assertEqual(seq[i], f.NUM)
                    expected[i] = f.LINKS.index(label)
                self.assertEqual(roles, expected)
                query = "Vexa or Nuro?", "trays", "pins", "ask:nuro", ()
                _, target, labels = f.encode(query, arm)
                self.assertEqual(f.ACTIONS[target], "ask_<name1>")
                self.assertEqual(labels, [-100]*f.WIDTH)
        for links in ((), ("ignore", "Nuro"), ("ignore", "Nuro", "Jovi")):
            with self.assertRaises(ValueError):
                f.encode((*row[:4], links), "ordered")

    def test_overflow_cannot_alias_existing_owner_or_be_supervised(self):
        raw = "Vexa Nuro Jovi Ulna Zovo Vexa Zovo"
        seq, names = self.tokens(raw)
        self.assertEqual(names, ("vexa", "nuro", "jovi", "ulna"))
        self.assertEqual(seq, (*self.fit.SLOTS, "<overflow>", "<name0>", "<overflow>"))
        for text, action, links in ((raw, "ask:Zovo", ()), (raw+" 5", "allocate", ("Zovo",))):
            with self.assertRaises(ValueError):
                self.fit.encode((text, "trays", "pins", action, links), "ordered")
        self.assertEqual(self.tokens("Vexa "*(self.fit.WIDTH+1)), ((), ()))
        with self.assertRaises(ValueError):
            self.tokens(raw, "unknown")

    def test_resolve_requires_all_addresses_and_keeps_speaker_roles(self):
        d, resolve = self.chat.Decision, self.chat.resolve
        names = ("named:vexa", "named:nuro")
        self.assertEqual(resolve(d("ask_<name1>"), names), d("ask_named:nuro"))
        vote = d("allocate", ("user", "<name1>", "ignore", "<name0>", "assistant"))
        self.assertEqual(resolve(vote, names),
                         d("allocate", ("user", names[1], "ignore", names[0], "assistant")))
        for bad in (d("ask_<name2>"), d("allocate", ("<name0>", "<name3>"))):
            self.assertEqual(resolve(bad, names), d("unclear"))

    def test_panel_decodes_the_fourth_slot_in_both_heads(self):
        f = self.fit
        action = f.torch.zeros(1, len(f.ACTIONS))
        roles = f.torch.zeros(1, f.WIDTH, len(f.LINKS))
        action[0, -1] = roles[0, 4, -1] = 1
        voter = Mock(vocab={}, return_value=(action, roles))
        panel = self.chat.Panel("ordered", (voter,))
        self.assertEqual(panel(f.SLOTS), self.chat.Decision("ask_<name3>"))
        action[0, f.ACTIONS.index("allocate")] = 2
        self.assertEqual(panel((*f.SLOTS, f.NUM)), self.chat.Decision("allocate", ("<name3>",)))
        roles[0, 4, 0] = 1
        self.assertEqual(panel((*f.SLOTS, f.NUM)), self.chat.Decision("unclear"))

    def session(self, *votes, **controls):
        policy = self.chat.Policy(original=Mock(), decide=lambda *_: True, panel=Mock(side_effect=votes),
                                  opening=lambda _: ("ratio", 0, 1, 2, 1), **controls)
        trial = self.chat.factory(policy)
        trial.expression = None
        self.assertIn("30 pins", trial.reply("15 trays need 6 pins per 3 trays."))
        return trial

    def test_reordered_query_drives_revision_and_reset_discards_identity(self):
        d, share = self.chat.Decision, self.share
        trial = self.session(d("allocate", ("<name1>", "<name0>")), d("ask_<name0>"),
                             d("revise", ("focus",)), d("ask_<name0>"), d("ask_whole"))
        trial.reply("Vexa and Nuro, 3 trays for Nuro and 5 for Vexa.")
        p = trial.problems
        self.assertEqual(p.shares, {"named:nuro": share(3, 2, 0), "named:vexa": share(5, 2, 1)})
        self.assertIsNone(p.focus)
        self.assertIn("6 pins", trial.reply("How many pins for Nuro?"))
        self.assertEqual(p.focus, "named:nuro")
        self.assertIn("message 2, amount 1", trial.basis)
        trial.reply("make that 4.")
        self.assertEqual(p.shares, {"named:nuro": share(4, 4, 0), "named:vexa": share(5, 2, 1)})
        self.assertIn("10 pins", trial.reply("How many pins for Vexa?"))
        self.assertIn("30 pins", trial.reply("How many pins in all?"))
        for call in trial.policy.panel.call_args_list:
            self.assertTrue(set(call.args[0]).isdisjoint({"nuro", "vexa"}))
        trial.reply("reset")
        fresh = trial.problems
        self.assertIsInstance(fresh, self.chat.Problems)
        self.assertEqual((fresh.shares, fresh.focus, fresh.addresses, fresh.turn), ({}, None, (), 0))
        self.assertIsNone(fresh.problem)

    def test_invalid_updates_and_unknown_queries_keep_previous_evidence(self):
        d = self.chat.Decision
        trial = self.session(d("allocate", ("<name0>",)), d("allocate", ("<name0>", "<name1>")),
                             d("allocate", ("<name0>", "<name0>")), d("allocate", ("<name0>",)),
                             d("ask_<name0>"), d("ask_<name1>"))
        trial.reply("Vexa takes 6 trays.")
        p = trial.problems
        for raw in ("Nuro gets 2 and 1.", "Nuro gets 2 and 3.", "Nuro gets 10.",
                    "How many for Nuro?", "How many for Vexa?"):
            with self.subTest(raw=raw):
                self.assertEqual(trial.reply(raw), p.clarify()[0])
                self.assertEqual(p.shares, {"named:vexa": self.share(6, 2, 0)})
                self.assertEqual(p.focus, "named:vexa")

    def test_token_and_memory_controls_are_independent(self):
        d = self.chat.Decision("allocate", ("<name0>", "<name1>"))
        hidden = self.session(d, view="collapsed")
        merged = self.session(d, merge_names=True)
        for trial in (hidden, merged):
            trial.reply("Vexa gets 3 and Nuro gets 4.")
        self.assertEqual(hidden.policy.panel.call_args.args[0].count("<name0>"), 2)
        self.assertEqual(set(hidden.problems.shares), {"named:vexa", "named:nuro"})
        self.assertIn("<name1>", merged.policy.panel.call_args.args[0])
        self.assertEqual(merged.problems.addresses, ("named:*", "named:*"))
        self.assertEqual(merged.problems.shares, {})

    def test_replacing_the_whole_expires_previous_shares(self):
        d = self.chat.Decision
        trial = self.session(d("allocate", ("<name0>",)), d("pass"), d("ask_<name0>"))
        trial.reply("Vexa gets 5.")
        p = trial.problems
        self.assertEqual(p.focus, "named:vexa")

        def correct(*args, **kwargs):
            p.original.problem = p.problem.edited(0, 18)
            return "36 pins", "corrected whole"

        with patch.object(p.original, "reply", side_effect=correct) as original:
            self.assertEqual(trial.reply("make the total 18 trays"), "36 pins")
            original.assert_called_once()
        self.assertEqual((p.shares, p.focus), ({}, None))
        self.assertEqual(trial.reply("How many for Vexa?"), p.clarify()[0])
