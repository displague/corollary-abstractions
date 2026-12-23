"""Synthetic prefix, timing and checkpoint checks with no model or GPU."""
from contextlib import nullcontext
import json
import sys
import unittest
from unittest.mock import Mock, call, patch

from experiments import count_source_reference, history_reference as capture


class HistoryReferenceTests(unittest.TestCase):
    def setUp(self):
        self.torch = Mock()
        self.torch.inference_mode.return_value = nullcontext()
        self.torch.cuda.max_memory_allocated.return_value = 1234
        self.enterContext(patch.dict(sys.modules, torch=self.torch))
        self.files = self.enterContext(patch.object(capture.reference, "files",
                                                    return_value={"model.safetensors": "fixture"}))
        self.generate = Mock()
        self.system = dict(mode="greedy", cap=192, revision=capture.reference.REV)
        self.load = self.enterContext(patch.object(capture.reference, "load",
                                                  return_value=(self.generate, self.system)))

    def test_complete_prefixes_timings_and_fresh_history(self):
        schedule = [[" A\n", "B", "reset", "D", "E"], [" A\n", "B"]]
        replies = ["  α\n ", "second", "half a", "", "end", "different", "last"]
        cuts = [True, False, True, False, False, False, True]
        self.generate.side_effect = [[row] for row in zip(replies, cuts, strict=True)]
        ticks = [0, 10, 11, 14, 19, 25, 32, 43, 63, 69, 71]
        with (patch.object(capture, "perf_counter_ns", side_effect=ticks),
              patch.object(capture.plain, "offline", wraps=capture.plain.offline) as offline):
            result = capture.run(schedule, "numeric")
        offline.assert_called_once_with()
        self.load.assert_called_once_with()
        self.torch.inference_mode.assert_called_once_with()
        self.torch.set_num_threads.assert_called_once_with(1)
        self.torch.cuda.synchronize.assert_called_once_with()
        self.torch.cuda.reset_peak_memory_stats.assert_called_once_with()
        self.assertEqual(capture.reference.CAP, 192)
        prompt = capture.reference.NUMERIC
        expected = []
        for history, answers in zip(schedule, (replies[:5], replies[5:]), strict=True):
            messages = capture.reference.conversation(prompt, history[0])
            expected.append(call([messages]))
            for answer, user in zip(answers[:-1], history[1:], strict=True):
                messages = [*messages, dict(role="assistant", content=answer),
                            dict(role="user", content=user)]
                expected.append(call([messages]))
        self.assertEqual(self.generate.call_args_list, expected)
        records = [dict(input=count_source_reference.digest(schedule[0]), replies=replies[:5],
                        cuts=cuts[:5], ns=32, turn_ns=[3, 5, 6, 7, 11]),
                   dict(input=count_source_reference.digest(schedule[1]), replies=replies[5:],
                        cuts=cuts[5:], ns=8, turn_ns=[6, 2])]
        self.assertEqual(result, dict(files=self.files.return_value, system=self.system,
                                      instruction=prompt, setup_ns=10, gpu_peak_allocated=1234,
                                      records=records))

    def test_shared_prompt_and_all_lengths_survive_json(self):
        schedule = [tuple("abcde"[:n]) for n in range(2, 6)]
        self.generate.return_value = [("ok", False)]
        result = json.loads(json.dumps(capture.run(schedule, "shared")))
        self.assertEqual(result["instruction"], capture.reference.FORMAT)
        for args in self.generate.call_args_list:
            self.assertEqual(args.args[0][0][0], dict(role="system", content=capture.reference.FORMAT))
        for history, record in zip(schedule, result["records"], strict=True):
            self.assertEqual(record["input"], count_source_reference.digest(history))
            self.assertEqual(record["replies"], ["ok"] * len(history))
            self.assertEqual(len(record["turn_ns"]), len(history))
            self.assertEqual(sum(record["turn_ns"]), record["ns"])

    def test_reject_invalid_schedule_and_prompt_before_loading(self):
        for schedule in (None, [], ["ab"], [["a"]], [list("abcdef")], [["a", None]],
                         [["a", "b"], ["c", " "]], [["a", "b", {"label": 2}]]):
            with self.subTest(schedule=schedule), self.assertRaises(ValueError):
                capture.run(schedule, "shared")
        with self.assertRaises(ValueError):
            capture.run([["a", "b"]], "invalid")
        self.files.assert_not_called()
        self.load.assert_not_called()

    def test_reject_checkpoint_change_after_generation(self):
        self.files.side_effect = [{"weights": "before"}, {"weights": "after"}]
        self.generate.return_value = [("ok", False)]
        with self.assertRaisesRegex(ValueError, "Changed reference checkpoint"):
            capture.run([["a", "b"]], "shared")
        self.assertEqual(self.generate.call_count, 2)

    def test_reject_wrong_revision_or_decoder_before_generation(self):
        for change in (dict(revision="other"), dict(mode="sampling"), dict(cap=64)):
            self.load.return_value = self.generate, dict(self.system, **change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "revision or decoder"):
                capture.run([["a", "b"]], "numeric")
        self.generate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
