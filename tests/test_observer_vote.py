"""Exercise the observer vote boundary with synthetic results and a stub native call."""

import ctypes as c
import json
from unittest import TestCase
from unittest.mock import Mock, call, patch

from experiments.owner_choice import native
from experiments.owner_replay import observer_vote as vote
from experiments.owner_replay.observer_model import Reading


class VoteFactoryTests(TestCase):
    def test_measurements_bind_both_panels_to_published_histories(self):
        from experiments.owner_replay.vote_cost import evidence, live_score
        root = vote.model.fit.ROOT
        cost = json.loads((root/"observer_vote.json").read_bytes())
        self.assertEqual(cost["ledger"], vote.model.PIN)
        frozen = json.loads((root/"observer_retention.json").read_bytes())
        self.assertEqual(cost["retention"]["digest"], live_score.digest(evidence(frozen)))
        for name in ("previous", "fresh"):
            baseline = json.loads((root/f"observer_{name}.json").read_bytes())
            for arm, method in (("words", "linked"), ("shape", "shape")):
                check = cost[name]["checks"][arm]
                self.assertEqual(check["trace"], baseline["observation"][method]["digest"])
                self.assertEqual(check["transcripts"], baseline["methods"][method]["transcripts"])
                self.assertEqual(check["calls"], 96)
            runs = cost[name]["sessions"]
            self.assertEqual(len(runs), 3)
            self.assertEqual(cost[name]["prediction"], all(x["median_reduction"] >= .15 for x in runs))
            for pair in runs:
                old, new = pair["earlier"], pair["fused"]
                self.assertEqual(old["calls"], 3*new["calls"])
                self.assertEqual(new["requests"], 128)
                self.assertEqual(new["reset"]["requests"], 128)
                self.assertAlmostEqual(pair["median_reduction"], 1-new["median_ms"]/old["median_ms"], places=4)

    def test_duration_changes_do_not_hide_an_answer_regression(self):
        from experiments.owner_replay.vote_cost import evidence
        r = json.loads((vote.model.fit.ROOT/"observer_retention.json").read_bytes())
        expected = evidence(r)
        for cohort in ("detour", "assent"):
            r[cohort]["timing"] = {"seconds": 7.1}
        self.assertEqual(expected, evidence(r))
        r["assent"]["codes"] = ""
        self.assertNotEqual(expected, evidence(r))

    def test_candidate_histories_are_separate(self):
        fast = Mock()
        with (patch.object(vote, "panels", return_value={"words": (Mock(), fast)}),
              patch.object(vote.model, "Sparse")):
            factory = vote.Factory()
        a, b = factory(), factory()
        self.assertIs(a.panel, fast)
        self.assertIs(a.panel, b.panel)
        a.advance(None)
        self.assertEqual(b.lines, ())

    def test_absent_binary_uses_checked_python_models(self):
        fits = {f"words-{s}": Mock(arm="words", vocab={}) for s in vote.learn.SEEDS}
        with (patch.object(vote, "panels", side_effect=FileNotFoundError),
              patch.object(vote.model, "load", return_value=fits) as load,
              patch.object(vote.model, "Sparse")):
            self.assertEqual(vote.Factory().panel.models, tuple(fits.values()))
            load.side_effect = ValueError("changed checkpoint")
            with self.assertRaisesRegex(ValueError, "changed checkpoint"):
                vote.Factory()


def result(act, owner=0, observer=0, listener=0, box=0, *, status=0):
    value = vote.Votes()
    value.status = status
    value.choices[:] = act, owner, observer, listener, box
    return value


class DecodeTests(TestCase):
    def test_layout_and_independent_split_votes(self):
        raw = result(4, 0, 255, 1, 31)
        self.assertEqual(c.sizeof(raw), 12)
        self.assertEqual(vote.Votes.choices.offset, 4)
        self.assertEqual(bytes(raw.choices), bytes([4, 0, 255, 1, 31]))
        self.assertEqual(vote.decode(raw, 32), Reading("edit", 0, None, 1, 31))
        self.assertEqual(vote.decode(result(255, 1, 0, 255, 255), 2), Reading(None, 1, 0, None, None))
        self.assertEqual(vote.decode(result(*[255]*5), 2), Reading(None, None, None, None, None))

    def test_act_indices_are_independent_of_sentence_length(self):
        for index, act in enumerate(("assert", "report", "deny", "maybe", "edit")):
            self.assertEqual(vote.decode(result(index), 2), Reading(act, 0, 0, 0, 0))

    def test_rejects_bad_status_length_act_and_each_out_of_range_address(self):
        for n in (-1, 0, 1, 33):
            with self.subTest(active=n), self.assertRaises(ValueError):
                vote.decode(result(0), n)
        for raw in (result(0, status=-1), result(0, status=1), result(5), result(254),
                    result(0, owner=3), result(0, observer=3), result(0, listener=3), result(0, box=254)):
            with self.subTest(status=raw.status, choices=list(raw.choices)), self.assertRaises(ValueError):
                vote.decode(raw, 3)


class FusedTests(TestCase):
    def setUp(self):
        self.reference = Mock(arm="words", vocab={"tavis": 4, "held": 5, "?": 6},
                              return_value=Reading("deny", 1, 0, 0, 0))
        self.weights = object()
        self.native = Mock(return_value=result(0, 1, 0, 255, 0))
        self.panel = vote.Fused(self.reference, self.weights, self.native)

    def test_sentence_bytes_have_null_slot_digit_mask_flags_and_padding(self):
        for arm, ids in (("words", [3, 4, 5, 2, 1, 6]), ("shape", [3, 1, 1, 2, 1, 6])):
            self.reference.arm = arm
            panel = vote.Fused(self.reference, self.weights, self.native)
            self.native.reset_mock()
            tokens = ["Tavis", "held", "13", "bins", "?"]
            self.assertEqual(panel(tokens), Reading("assert", 1, 0, None, 0))
            self.native.assert_called_once()
            weights, sentence = self.native.call_args.args
            self.assertIs(weights, self.weights)
            self.assertIsInstance(sentence, native.Sentence)
            flags = [0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0]
            self.assertEqual(bytes(sentence), bytes(ids) + bytes(26) + bytes(flags) + bytes(52))
            self.assertEqual((panel.calls, panel.fallbacks), (1, 0))
        self.reference.assert_not_called()

    def test_empty_or_long_inputs_skip_both_backends_and_boundaries_run_once(self):
        for size in (0, 32, 33):
            self.assertEqual(self.panel(["word"]*size), Reading(None, None, None, None, None))
        self.native.assert_not_called()
        self.assertEqual((self.panel.calls, self.panel.fallbacks), (0, 0))
        for size in (1, 31):
            self.native.return_value = result(1, size)
            self.assertEqual(self.panel(["word"]*size), Reading("report", size, 0, 0, 0))
        self.assertEqual(self.native.call_count, 2)
        self.assertEqual((self.panel.calls, self.panel.fallbacks), (2, 0))
        self.reference.assert_not_called()

    def test_invalid_results_and_call_failures_retry_the_same_tokens_once(self):
        failures = [result(1, status=1), result(5), result(255, box=2),
                    c.ArgumentError("layout"), OSError("unavailable")]
        self.native.side_effect = [*failures, result(4, 1)]
        inputs = [[name] for name in ("A", "B", "C", "D", "E")]
        for tokens in inputs:
            self.assertIs(self.panel(tokens), self.reference.return_value)
        self.assertEqual(self.panel(["F"]), Reading("edit", 1, 0, 0, 0))
        self.assertEqual(self.reference.call_args_list, [call(t) for t in inputs])
        self.assertEqual((self.native.call_count, self.panel.calls, self.panel.fallbacks), (6, 6, 5))

    def test_encoding_does_not_wrap_oversized_vocabulary_ids(self):
        self.reference.vocab["invalid"] = 256
        self.assertIs(self.panel(["invalid"]), self.reference.return_value)
        self.native.assert_not_called()
        self.reference.assert_called_once_with(["invalid"])
        self.assertEqual((self.panel.calls, self.panel.fallbacks), (1, 1))

    def test_qualification_requires_native_work_and_complete_reading_parity(self):
        self.reference.side_effect = lambda tokens: self.reference.return_value if tokens else Reading(*(None,)*5)
        self.native.return_value = result(2, 1, 0, 255, 0)
        with self.assertRaisesRegex(ValueError, "Changed"):
            vote.compare(self.panel, ["word"])
        self.native.return_value = result(2, status=1)
        with self.assertRaisesRegex(ValueError, "Missing"):
            vote.compare(self.panel, ["word"])
        self.native.side_effect = [result(2, status=1), result(2, 1)]
        self.assertEqual(vote.compare(self.panel, ["", "a", "b"]), {"calls": 2, "retries": 1})
