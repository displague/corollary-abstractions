"""The learned plan reader has no authority to change the conversation."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from dialogue import Chat
from tests.test_rate_scenario import WALK


class PreviewTests(unittest.TestCase):
    def test_no_checkpoint_needs_no_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            chat = Chat(compare=True, weights=Path(directory) / "missing.pt")
            chat.reply(WALK[0])
            self.assertIn("1700 miles", chat.reply(WALK[1]))
            self.assertEqual(chat.edit_status, "no checkpoint")

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch")
    def test_bad_weights_leave_rule_path_available(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rate-grammar" / "gru-11.pt"
            path.parent.mkdir()
            path.write_bytes(b"")
            chat = Chat(compare=True, weights=path.parent.parent / "scaling.pt")
            chat.reply(WALK[0])
            self.assertIn("1700 miles", chat.reply(WALK[1]))
            self.assertEqual(chat.edit_status, "unavailable")

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch")
    def test_disagreement_changes_neither_answer_nor_history(self):
        chat = Chat(compare=True)
        chat.reply(WALK[0])
        chat.edit_status = "on demand"
        with patch("rate_grammar.load") as load:
            load.return_value.read.return_value = [["span", "2"]]
            reply = chat.reply(WALK[1])
            load.return_value.read.assert_called_once_with(WALK[1])
        self.assertIn("1700 miles", reply)
        self.assertIn("Tiny edit preview only", reply)
        self.assertIn("5000 miles", reply)
        self.assertEqual(chat.scenario.current.amount(), 1700)
        self.assertNotIn("5000", str(chat.recent))
        self.assertNotIn("5000", chat.basis)
        chat.reply("reset")
        self.assertIsNone(chat.scenario)


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch")
class GrammarTests(unittest.TestCase):
    def test_no_role_in_literal_tokens(self):
        from rate_grammar import literals, decode
        self.assertEqual(list(literals("half")), [("<factor>", "1/2")])
        tokens = list(literals("half half"))
        self.assertEqual(decode(tokens, [1, 2]), [["rate", "1/2"], ["span", "1/2"]])
        for bad in ([1, 1], [3, 0], [1, 4]):
            self.assertEqual(decode(tokens, bad), [])

    def test_training_excludes_compound_undo(self):
        from train_rate_grammar import examples
        from rate_grammar import LABELS, LIMIT
        rows = examples()
        undo = LABELS.index("undo")
        self.assertTrue(any(undo in tags for tags in rows.values()))
        self.assertTrue(all(sum(t != 0 for t in tags) == 1 for tags in rows.values() if undo in tags))
        self.assertTrue(all(len(x) == len(y) <= LIMIT for x, y in rows.items()))

    def test_control_is_permutation_equivariant(self):
        import torch
        from rate_grammar import Tagger
        control = Tagger(dict.fromkeys(range(7)), "bag")
        a = torch.tensor([[3, 5, 4, 2, 0]])
        turn = [1, 0, 3, 2, 4]
        torch.testing.assert_close(control(a[:, turn]), control(a)[:, turn])
