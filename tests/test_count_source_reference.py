"""Synthetic two-turn sessions. No writer, checkpoints, GPU or answer keys."""
from contextlib import nullcontext
from hashlib import sha256
import json
import sys
import unittest
from unittest.mock import Mock, call, patch

from experiments import count_source_reference as capture


class CountSourceReferenceTests(unittest.TestCase):
    def test_raw_history_resets_and_both_turns_count(self):
        scene = "Two apples, three forks."
        schedule = [(scene, "How many fruits?"), (scene, "How many utensils?")]
        first = "  I see two apples.\nFinal: 2\n "
        generate = Mock(side_effect=[[(first, True)], [("Final: 2", False)],
                                     [("OK", False)], [("Maybe 3", True)]])
        system = dict(mode="greedy", cap=capture.reference.CAP, revision=capture.reference.REV)
        files = {"model.safetensors": "fixture"}
        torch = Mock()
        torch.inference_mode.return_value = nullcontext()
        torch.cuda.max_memory_allocated.return_value = 1234
        with (patch.dict(sys.modules, torch=torch),
              patch.object(capture.plain, "offline", wraps=capture.plain.offline) as offline,
              patch.object(capture.reference, "files", return_value=files),
              patch.object(capture.reference, "load", return_value=(generate, system)) as load,
              patch.object(capture, "perf_counter_ns", side_effect=[0, 10, 11, 14, 21, 23, 36, 37])):
            result = capture.run(schedule)
        load.assert_called_once_with()
        offline.assert_called_once_with()
        torch.inference_mode.assert_called_once_with()
        torch.set_num_threads.assert_called_once_with(1)
        torch.cuda.reset_peak_memory_stats.assert_called_once_with()
        self.assertEqual(capture.reference.CAP, 192)
        prompt = capture.reference.FORMAT
        start = [dict(role="system", content=prompt), dict(role="user", content=scene)]
        expected = []
        for (_, question), reply in zip(schedule, (first, "OK"), strict=True):
            full = [*start, dict(role="assistant", content=reply), dict(role="user", content=question)]
            expected.extend([call([start]), call([full])])
        self.assertEqual(generate.call_args_list, expected)
        records = [dict(input=capture.digest(schedule[0]), replies=[first, "Final: 2"],
                        cuts=[True, False], first_ns=3, final_ns=7, ns=10),
                   dict(input=capture.digest(schedule[1]), replies=["OK", "Maybe 3"],
                        cuts=[False, True], first_ns=13, final_ns=1, ns=14)]
        self.assertEqual(result, dict(files=files, system=system, instruction=prompt,
                                      setup_ns=10, gpu_peak_allocated=1234, records=records))

    def test_digest_binds_exact_turns_and_survives_json(self):
        pair = ("ab", "c")
        self.assertEqual(capture.digest(pair), sha256(b'["ab", "c"]').hexdigest())
        self.assertEqual(capture.digest(pair), capture.digest(json.loads(json.dumps(pair))))
        for other in (("a", "bc"), ("ab", " c"), ("c", "ab")):
            self.assertNotEqual(capture.digest(pair), capture.digest(other))

    def test_reject_incomplete_or_labelled_scripts_before_model_load(self):
        with patch.object(capture.reference, "files") as files:
            for schedule in ([], ["ab"], [("a", " ")], [("a", None)], [("a", "b", 3)]):
                with self.subTest(schedule=schedule), self.assertRaises(ValueError):
                    capture.run(schedule)
            files.assert_not_called()


if __name__ == "__main__":
    unittest.main()
