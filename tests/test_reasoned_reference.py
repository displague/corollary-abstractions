"""Synthetic prompt and scoring checks. No model, challenge or answer files."""
from contextlib import nullcontext
import sys
import unittest
from unittest.mock import Mock, patch

from experiments.owner_replay import reasoned_reference as run


class ReasonedReferenceTests(unittest.TestCase):
    def test_same_context_and_instruction_until_the_output_request(self):
        prefix = run.in_chat.INSTRUCTION.split("Output ", 1)[0]
        self.assertTrue(prefix.endswith("a current quantity does not tell you the limit. "))
        self.assertEqual(run.INSTRUCTION, prefix + (
            "You may reason briefly. End with a separate line Final: X where X is the requested "
            "nonnegative integer or MISSING if unknown."))

    def test_bare_and_final_lines_including_zero(self):
        for text, expected in (
            ("0", 0), (" 007\n", 7), (" MISSING ", "missing"),
            ("The limit is 10.\r\nFinal: 0", 0),
            ("I see 2 but the limit is unspecified.\nFinal: MISSING", "missing"),
            ("The count changed.\n**Final answer:** 6", 6),
            ("**Final: 3**", 3), ("FINAL: **MISSING**", "missing"),
        ):
            with self.subTest(text=text):
                self.assertEqual(run.decode(text, False), expected)
                self.assertIsNone(run.decode(text, True))

    def test_no_trailing_explanation_or_last_number_shortcut(self):
        for text in (
            "", None, 7, "7.", "7 crates", "3 or 7", "missing", "Unknown", "ASK", "REFUSE",
            "Final: UNKNOWN", "Final: +3", "Final: -2", "Final: 5/1", "Final: 2.0", "Final: ５",
            "There are 3.\n3", "Count changed.\nMISSING", "I got Final: 3", "Final: 7\nThanks",
            "First 4\nFinal: 7, not 4.", "Final:\n6", "Final: 2**", "Final: **2",
        ):
            with self.subTest(text=text):
                self.assertIsNone(run.decode(text, False))

    def test_same_order_and_denominator_with_mock_gpu(self):
        stories = [dict(id=i, lines=["Up to 3 shells.", "No further news."],
                        limit="Maximum?", now="Current?") for i in range(1, 25)]
        keys = [dict(id=i, limit=[3, 0], now=[None, None]) for i in range(1, 25)]
        responses = [("3", True), ("Here are 5", False), ("Final: 0", False), ("MISSING", False)]
        responses += [("Limit alone.\nFinal: 3", False), ("No report.\nFinal: MISSING", False)]*22
        generate = Mock(side_effect=[[response] for response in responses])
        torch = Mock()
        torch.inference_mode.return_value = nullcontext()
        torch.cuda.max_memory_allocated.return_value = 765
        pins = {"model.safetensors": "fixture"}
        meta = {"mode": "greedy"}
        with (patch.dict(sys.modules, torch=torch),
              patch.object(run.scope_eval, "read", side_effect=[stories, keys]),
              patch.object(run.scope_eval.in_chat, "read", side_effect=AssertionError),
              patch.object(run.long_reference, "files", return_value=pins),
              patch.object(run.long_reference, "load", return_value=(generate, meta)),
              patch.object(run.plain, "offline", wraps=run.plain.offline) as offline):
            result = run.reference_run()
        offline.assert_called_once_with()
        torch.cuda.reset_peak_memory_stats.assert_called_once_with()
        self.assertEqual(generate.call_count, 48)
        for call, q in zip(generate.call_args_list, ["Maximum?", "Current?"]*24, strict=True):
            expected = run.long_reference.conversation(run.INSTRUCTION, "\n".join([*stories[0]["lines"], q]))
            self.assertEqual(call.args[0], [expected])
        self.assertEqual(result["prompt"], run.INSTRUCTION)
        self.assertEqual((result["files"], result["system"]), (pins, meta))
        self.assertEqual(result["gpu_peak_allocated_bytes"], 765)
        self.assertEqual(result["format_failures"], 1)
        fresh = result["fresh"]
        self.assertEqual(fresh["timing"]["requests"], 48)
        self.assertEqual(fresh["hits"], "--x+" + "+"*44)
        self.assertEqual(fresh["pairs"], 22)
        self.assertEqual(fresh["total"]["abstained"], 2)
        self.assertEqual(fresh["total"]["cut"], 1)
        self.assertEqual(fresh["total"]["checked"], 0)


if __name__ == "__main__":
    unittest.main()
