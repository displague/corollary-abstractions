"""Isolate optional native approvals. These tests never load a native binary."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    import expression_engine as engine
    from dialogue import Chat


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(Path(engine.__file__).parent), *sys.path]))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(Path, "home", return_value=root))
        self.enterContext(patch.multiple(engine, BINARY=root/"expression", _RUST=root/"source.rs",
                                         _PYTHON=root/"source.py", _ABI=root/"abi.rs",
                                         _selected=False, _native=None))
        for path in engine.BINARY, engine._RUST, engine._PYTHON, engine._ABI:
            path.write_bytes(b"fixture\r\n")
        self.qualify = self.enterContext(patch.object(engine.expression_parity, "qualify",
                                                     return_value={"matched": 6058}))
        self.launch = self.enterContext(patch.object(engine, "Native"))
        self.launch.return_value.evaluate.side_effect = engine.formal_expression.evaluate

    def test_local_proof_required_and_rollback_on_new_process(self):
        self.assertEqual(engine.evaluate("2+3"), "5")
        self.launch.assert_not_called()
        engine._qualify()
        self.assertEqual(engine.backend(), "python")
        self.qualify.assert_called_once_with(engine.expression_parity.BINARY, self.launch.return_value.evaluate)
        engine._selected = False
        engine._RUST.write_bytes(b"fixture\n")
        engine._PYTHON.write_bytes(b"fixture\n")
        self.assertEqual(engine.backend(), "rust")
        engine._stamp().unlink()
        self.assertEqual(engine.backend(), "rust")
        engine._native, engine._selected = None, False
        self.assertEqual(engine.backend(), "python")

    def test_changed_library_abi_or_grammar_does_not_load(self):
        engine._qualify()
        self.launch.reset_mock()
        for path in engine.BINARY, engine._RUST, engine._PYTHON, engine._ABI:
            path.write_bytes(b"changed")
            engine._selected = False
            self.assertEqual(engine.backend(), "python")
            path.write_bytes(b"fixture\r\n")
        self.launch.assert_not_called()

    def test_failed_or_racing_qualification_cannot_create_approval(self):
        self.qualify.side_effect = ValueError("mismatch")
        with self.assertRaises(ValueError):
            engine._qualify()
        self.qualify.side_effect = lambda *args: engine.BINARY.write_bytes(b"replacement")
        with self.assertRaises(ValueError):
            engine._qualify()
        self.assertFalse(engine._stamp().exists())

    def test_failed_publication_preserves_the_old_receipt_and_removes_the_temporary(self):
        path = engine._stamp()
        path.parent.mkdir(parents=True)
        path.write_bytes(b"older")
        with patch.object(engine.os, "replace", side_effect=OSError("locked")), self.assertRaises(OSError):
            engine._qualify()
        self.assertEqual(path.read_bytes(), b"older")
        self.assertEqual(list(path.parent.iterdir()), [path])
        self.assertEqual(engine.backend(), "python")

    def test_chat_and_multiline_do_not_select_a_backend(self):
        for text in ("What is 2 + 2?", "1+1\n2+2", "2+3\r", "3+５", "1"*1025, None):
            self.assertIsNone(engine.evaluate(text))
        self.assertFalse(engine._selected)

    def test_incompatible_binding_and_failure_fall_back_to_reference(self):
        engine._qualify()
        self.launch.side_effect = AttributeError("missing symbol")
        self.assertEqual(engine.evaluate("1-2*3"), "-5")
        self.assertEqual(engine.backend(), "python")
        self.launch.side_effect = None
        engine._selected = False
        self.launch.return_value.evaluate.side_effect = ValueError("invalid response")
        self.assertEqual(engine.evaluate("true or false"), "True")
        self.assertEqual(engine.backend(), "python")

    def test_chat_explanations_and_reset_are_specific_to_a_turn(self):
        chat = Chat()
        self.assertEqual(chat.reply("3*(4+2)="), "18")
        self.assertIn("3*(4+2)=", chat.reply("why?"))
        self.assertEqual(chat.reply("not True or False is"), "False")
        basis = chat.reply("why?")
        self.assertIn("not True or False", basis)
        self.assertNotIn("3*(4+2)", basis)
        chat.reply("reset")
        self.assertNotIn("not True", chat.reply("why?"))
        self.assertFalse(chat.recent[:-1])

    def test_chat_default_retains_rate_memory_without_mixing_explanations(self):
        chat = Chat()
        self.assertIn("2500", chat.reply("If I walk 50 miles per day, how far could I walk in 50 days?"))
        self.assertEqual(chat.reply("5 - 6"), "-1")
        self.assertIn("5 - 6", chat.reply("Why?"))
        self.assertNotIn("2500", chat.basis)
        self.assertIn("2500", chat.reply("How far would that be?"))
        self.assertIsNone(engine.evaluate("What if 2+3 were 4?"))
        self.assertIsNone(engine.evaluate("8 / 3"))

    def test_expression_expires_pending_identity_actions(self):
        chat = Chat()
        chat.reply("I'm Marques.")
        chat.reply("2+2")
        chat.reply("yes")
        self.assertFalse(chat.identity.name)
        chat.reply("Call me Beth.")
        chat.reply("3+5")
        chat.reply("I meant Sarah")
        self.assertEqual(chat.identity.name, "Beth")
        chat.reply("I like running.")
        chat.reply("True or False")
        chat.reply("Actually, I like baking.")
        self.assertIn("running", chat.reply("What do I like?"))
