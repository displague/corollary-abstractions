"""Synthetic address and source alignment. No external data or model weights."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    import event_roles as roles


class ScopeTests(unittest.TestCase):
    def test_scope_requires_all_digit_tokens_in_one_sentence(self):
        self.assertEqual(roles.quantity_sentence(roles.tokens("Ada left. Mia packed 4 or 5. Pia watched.")), (3, 9))
        for raw in ("I have 4. Mia has 5.", "I have 3.5.", "There were 7 and 8. Then 10.", "There was 4."):
            words = roles.tokens(raw)
            self.assertEqual(roles.quantity_sentence(words), (0, len(words)))
        self.assertEqual(roles.restore(roles.Frame(1, None, True), 4), roles.Frame(5, None, True))

    def test_complete_pair_needs_action_and_explicit_veto(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]), patch.dict(
                sys.modules, event_capture=Mock(chat=roles)):
            import event_score
        scene = "Pia packed 7 bags and 3 boxes."
        pairs = [(scene, f"Did {person} pack any?") for person in ("Pia", "Mia")]
        labels = [dict(actor="Pia", owner=n, verb="pack", event="packed", value=v)
                  for n, v in (("Pia", 10), ("Mia", None))]
        rows = [dict(link=dict(source=dict(person=0, verb=1, ambiguous=False),
                               query=dict(person=1, verb=2, ambiguous=False),
                               start=len(roles.tokens(scene)), decision=word))
                for word in ("regular", "other person")]
        marks = dict(strict=dict(confirmed_pairs=[1], explicit=[2]), operands=[1], owners=[1])
        def supported():
            return event_score.support(rows, pairs, labels, marks)["supported_pairs"]
        self.assertEqual(supported(), [1])
        rows[1]["link"]["decision"] = "other action"
        self.assertEqual(supported(), [])
        rows[1]["link"]["decision"] = "other person"
        rows[0]["link"]["source"]["verb"] = 2
        self.assertEqual(supported(), [])

    def test_case_alone_and_unrelated_bystanders_are_not_contrasts(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]), patch.dict(
                sys.modules, event_capture=Mock(chat=roles)):
            import event_score
        def test_pair(kind, person, first, second):
            a, b = ("", f"Did Pia {first}?"), ("", f"Did {person} {second}?")
            x = dict(value=5, owner="Pia", actor="Pia", verb=first)
            y = dict(value=None, owner=person, actor="Pia", verb=second)
            event_score.contrast(kind, a, b, x, y)
        test_pair("action", "Pia", "pack", "sell")
        test_pair("owner", "Sue", "pack", "pack")
        for row in (("owner", "PIA", "pack", "pack"), ("action", "Pia", "pack", "PACK"),
                    ("action", "Sue", "pack", "sell")):
            with self.assertRaises(ValueError):
                test_pair(*row)

    @unittest.skipUnless(find_spec("torch"), "requires Torch")
    def test_combined_width_limit_with_offsets_and_unseen_verb(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            # Keep native Torch modules in the import cache after replay stubbing.
            import typed_request
            with patch.dict(sys.modules, typed_replay=Mock(typed=typed_request)):
                import event_chat
        def read(words, query):
            return roles.Frame(1, 2) if query else roles.Frame(0, 1)
        base = Mock()
        base.decisions.side_effect = lambda words: [(True, [0]*len(words))]*3
        attempt = event_chat.Attempt(event_chat.Method("both", base, read, {}))
        attempt.previous = " ".join(["Still"]*82)+". Bea fleeped 7 bags and 3 boxes."
        text = attempt.previous+" Did Bea fleep any?"
        words = typed_request.reader.tokens(text)
        self.assertEqual(len(words), 96)
        result = attempt.request(words, 91, text)
        self.assertEqual(result["people"], [83, 92])
        self.assertEqual(attempt.link["decision"], "regular")
        self.assertEqual(attempt.link["span"], (83, 91))
