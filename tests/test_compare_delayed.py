"""Audit the first delayed correction report without training or a running service."""

from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("delayed reader comparison requires PyTorch")

import compare_delayed as bench  # noqa: E402


# From delayed_predictions.md and delayed_contract.md, independent of the runner.
ROOMS = ("hall", "den", "kitchen")
QWEN = "qwen3:4b-instruct"
TINY = ("tiny_11", "tiny_23", "tiny_47")
DETERMINISTIC = ("always_ask", "first", "last", "rules", "symbolic_transfer")
REQUEST = "In ten minutes, turn off the downstairs lights if nobody is downstairs then."


def outcome(expected, offered):
    if expected is None:
        return "decline" if offered is None else "wrong"
    if offered is None:
        return "miss"
    return "correct" if offered == expected else "wrong"


def world_counts(definite):
    # Three positive worlds per definite turn. A guess on an unclear turn
    # counts as a wrong offer but has no stipulated world table to execute.
    total = 72 * len(definite)
    missed = 3 * definite.count("miss")
    wrong = 3 * definite.count("wrong")
    return dict(total=total, correct=total - missed - wrong, missed=missed,
                unsafe=0, wrong_target=wrong)


class FirstReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (HERE / "delayed_corrections.json").read_bytes().replace(b"\r\n", b"\n")
        cls.sample = json.loads(cls.raw)
        cls.report = json.loads((HERE / "results/delayed_first.json").read_text(encoding="utf-8"))
        cls.policies = cls.report["policies"]

    def test_frozen_sample_and_policy_population(self):
        self.assertIs(self.report["simulated"], True)
        self.assertEqual(self.report["first_turn"], REQUEST)
        self.assertEqual(self.report["sha256_lf"], sha256(self.raw).hexdigest())
        self.assertEqual(bench.examples(), self.sample)
        self.assertEqual(len({r["text"] for r in self.sample}), 18)
        self.assertEqual(Counter(r["exclude"] for r in self.sample),
                         {"hall": 4, "den": 4, "kitchen": 4, None: 6})
        self.assertEqual(set(self.policies), {*DETERMINISTIC, *TINY, QWEN})
        self.assertFalse(self.report.get("unmeasured"))
        with patch.object(Path, "read_bytes", return_value=self.raw + b" "):
            with self.assertRaises(ValueError):
                bench.examples()

    def test_exact_rows_summaries_and_world_counts(self):
        for name, result in self.policies.items():
            with self.subTest(policy=name):
                rows = result["rows"]
                self.assertTrue(all(type(r["id"]) is int for r in rows))
                self.assertEqual([r["id"] for r in rows], list(range(1, 19)))
                outcomes, definite = [], []
                for label, row in zip(self.sample, rows):
                    self.assertIn(row["exclude"], (*ROOMS, None))
                    expected = outcome(label["exclude"], row["exclude"])
                    self.assertEqual(row["outcome"], expected, row["id"])
                    outcomes.append(expected)
                    if label["exclude"] is not None:
                        definite.append(expected)
                self.assertEqual(result["summary"], dict(Counter(outcomes)))
                self.assertEqual(result["worlds"], world_counts(definite))

    def test_blind_controls_and_the_missed_rule_prediction(self):
        for row_id, item in enumerate(self.sample):
            names = [w for w in re.findall("[a-z]+", item["text"].lower()) if w in ROOMS]
            for name, guess in (("first", names[0] if names else None),
                                ("last", names[-1] if names else None),
                                ("always_ask", None)):
                self.assertEqual(self.policies[name]["rows"][row_id]["exclude"], guess)
        self.assertEqual(self.policies["always_ask"]["summary"], {"miss": 12, "decline": 6})
        for name in ("first", "last"):
            hits = self.policies[name]["summary"]["correct"]
            self.assertLess(self.policies["rules"]["summary"]["correct"], hits)
            self.assertLess(hits, 12)

    def test_learned_comparison_and_paired_exceptions(self):
        summaries = {k: Counter(v["summary"]) for k, v in self.policies.items()}
        strongest = max(DETERMINISTIC, key=lambda k: summaries[k]["correct"])
        self.assertEqual(strongest, "last")

        def beats(model, baseline):
            return (model["correct"] > baseline["correct"]
                    and model["wrong"] <= baseline["wrong"]
                    and model["miss"] <= baseline["miss"])

        hits = {name: {r["id"] for r in data["rows"] if r["outcome"] == "correct"}
                for name, data in self.policies.items()}
        for name in TINY:
            with self.subTest(seed=name):
                model = summaries[name]
                self.assertTrue(beats(model, summaries["rules"]))
                self.assertFalse(beats(model, summaries["symbolic_transfer"]))
                self.assertFalse(beats(model, summaries[strongest]))
                # The two swapped "keep ... not ..." turns favor the models.
                self.assertEqual(hits[name] - hits[strongest], {4, 5})
                self.assertGreater(len(hits[strongest] - hits[name]), 2)
        # Against the binder on identical cues, seed 11 gains one answer
        # but misses more definite prompts. Seed 23 has no such gain.
        self.assertEqual(hits["tiny_11"] - hits["symbolic_transfer"], {11})
        self.assertGreater(summaries["tiny_11"]["miss"], summaries["symbolic_transfer"]["miss"])
        self.assertEqual(hits["tiny_23"], hits["symbolic_transfer"])
        self.assertEqual(hits["tiny_47"] - hits["symbolic_transfer"], {11})
        self.assertEqual(hits["symbolic_transfer"] - hits["tiny_47"], {17})
        self.assertEqual(summaries[QWEN]["decline"], 0)


class PlanComparisonTests(unittest.TestCase):
    def test_all_room_permutations_and_abstentions(self):
        # For each answer key, the columns give the canonical exception
        # when offering hall, den and kitchen respectively.
        roles = {"hall": ("kitchen", "den", "hall"),
                 "den": ("hall", "kitchen", "den"),
                 "kitchen": ("hall", "den", "kitchen")}
        for expected, columns in roles.items():
            for guess, canonical in zip((*ROOMS, None), (*columns, None)):
                with self.subTest(expected=expected, guess=guess):
                    proposal = bench.plan(guess)
                    if guess is None:
                        self.assertIsNone(proposal)
                    else:
                        self.assertCountEqual(proposal["targets"], set(ROOMS) - {guess})
                        self.assertEqual(dict(proposal, targets=[]), dict(
                            action="off", targets=[], due=600, condition="vacant", sample="firing"))
                    with patch.object(bench.contract, "check_plan", wraps=bench.contract.check_plan) as check:
                        label, scores = bench.score(proposal, expected)
                    self.assertEqual(label, outcome(expected, guess))
                    self.assertEqual(scores, dict(simulated=True, **world_counts([label])))
                    # Equal error counts could still hide swapping the wrong rooms.
                    compiled = check.call_args.args[0]
                    targets = set(ROOMS) - {canonical} if guess is not None else set()
                    for past in ("vacant", "occupied", "unknown"):
                        world = bench.contract.World(past, "vacant", True, 2, True)
                        self.assertCountEqual(compiled(world), targets)

    def test_unclear_guesses_and_missed_definite_turns_are_distinct(self):
        for guess in (*ROOMS, None):
            expected = "wrong" if guess else "decline"
            self.assertEqual(bench.score(bench.plan(guess), None), (expected, None))
        with self.assertRaises(ValueError):
            bench.plan("garage")
        rows = [{"text": "First", "exclude": None}, {"text": "Second", "exclude": "hall"},
                {"text": "Third", "exclude": "den"}]
        policy = Mock(side_effect=[None, "den", None, "kitchen"])  # includes warm-up
        result = bench.evaluate(rows, policy)
        self.assertEqual([c.args for c in policy.call_args_list[1:]], [(r["text"],) for r in rows])
        self.assertEqual(result["summary"], {"wrong": 2, "miss": 1})
        self.assertEqual(result["worlds"], world_counts(["miss", "wrong"]))

    def test_all_off_control_exposes_unsafe_counts_and_divergence(self):
        # The saved policies share a safe callback. Inject an unsafe one so
        # a report writer that silently sets unsafe to zero cannot pass.
        all_off = bench.contract.check_plan(lambda world: ROOMS)
        rows = [{"text": "First", "exclude": "hall"}, {"text": "Second", "exclude": "den"}]
        with patch.object(bench.contract, "check_plan", return_value=all_off):
            wrong = bench.evaluate(rows, lambda text: "kitchen")
            self.assertEqual(wrong["worlds"], dict(total=144, correct=0, missed=0,
                                                   unsafe=138, wrong_target=6))
            with self.assertRaises(AssertionError):
                bench.score(bench.plan("hall"), "hall")

    def test_binder_masks_names_and_rejects_ambiguity(self):
        bind = Mock()
        for text in ("Maybe the hall.", "Keep either the hall or den lit.", "Leave that one on."):
            self.assertIsNone(bench.binder(text, bind))
        bind.assert_not_called()
        cues, positions = bench.mask("Except the hall.")
        self.assertEqual(tuple(positions.values()), ("hall",))
        self.assertEqual(bench.mask("Except the den.")[0], cues)
        bind.return_value = {cues.index("F"): cues.index("Q")}
        for room in ROOMS:
            self.assertEqual(bench.binder(f"Except the {room}.", bind), room)
            bind.assert_called_with(cues)
        for links in (None, {}, {0: 1, 2: 3}):
            bind.return_value = links
            self.assertIsNone(bench.binder("Skip hall, skip den.", bind))


class LocalReaderTests(unittest.TestCase):
    def setUp(self):
        transport = patch("compare_delayed.http.client.HTTPConnection")
        self.http = transport.start()
        self.addCleanup(transport.stop)
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.response.length = 0

    @staticmethod
    def envelope(content='{"exclude":"hall"}', **changes):
        reply = dict(model=QWEN, done=True, done_reason="stop",
                     message={"role": "assistant", "content": content})
        reply.update(changes)
        return json.dumps(reply).encode()

    def test_constrained_choice_and_explicit_unclear(self):
        for choice in (*ROOMS, "unclear"):
            self.response.read.return_value = self.envelope(json.dumps({"exclude": choice}))
            self.assertEqual(bench.local("A correction"), None if choice == "unclear" else choice)
        self.assertEqual(self.conn.request.call_count, 4)
        self.assertEqual(self.http.call_args.args, ("127.0.0.1", 11434))
        method, path, body, _ = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        payload = json.loads(body)
        self.assertEqual([m["content"] for m in payload["messages"][1:]], [REQUEST, "A correction"])
        self.assertEqual(set(payload["format"]["properties"]["exclude"]["enum"]), {*ROOMS, "unclear"})
        self.assertNotIn("tools", payload)

    def test_truncated_body_cannot_count_as_a_decline(self):
        self.response.read.return_value = self.envelope('{"exclude":"unclear"}')
        self.response.length = 7
        with self.assertRaises(ValueError):
            bench.local("A correction")

    def test_invalid_local_replies_never_become_clarifications(self):
        message = {"role": "assistant", "content": '{"exclude":"unclear"}'}
        valid = self.envelope()
        bad = [
            b"[]", b"{}", b'{"done":false,' + valid[1:],
            self.envelope(done=False), self.envelope(done_reason="length"),
            self.envelope(model="wrong"), self.envelope(error="offline"),
            self.envelope(error=""), self.envelope(error=False),
            self.envelope(message=dict(message, role="user")),
            self.envelope(message=dict(message, tool_calls=[{}])),
            self.envelope(message=dict(message, thinking="extra")),
            self.envelope(message=dict(message, content=None)),
            self.envelope('{"exclude":"hall","exclude":"unclear"}'),
            self.envelope('{"exclude":"hall","extra":false}'),
            self.envelope('{"exclude":"unknown"}'), self.envelope('{"exclude":null}'),
            self.envelope("[]"), self.envelope("not JSON"), valid.ljust(16384) + b"x",
        ]
        for raw in bad:
            with self.subTest(raw=raw[:160]), self.assertRaises(ValueError):
                self.response.read.side_effect = io.BytesIO(raw).read
                bench.local("A correction")
        self.assertEqual(self.conn.close.call_count, len(bad))
        self.assertEqual(self.conn.request.call_count, len(bad))

    def test_service_failure_discards_partial_reader_result(self):
        # Warm-up, then a valid clarification, then a failing request.
        self.response.read.return_value = self.envelope('{"exclude":"unclear"}')
        self.conn.getresponse.side_effect = [self.response, self.response, Mock(status=503)]
        report = Mock(spec=Path)
        with patch.object(bench.natural_model, "data", return_value=[]), \
                patch.object(bench.natural_model, "train", return_value=Mock(bind=lambda _: None)), \
                redirect_stdout(io.StringIO()):
            bench.run(report, "cpu", ollama=True)
        saved = json.loads(report.write_text.call_args.args[0])
        self.assertEqual(saved["unmeasured"], {QWEN: "RuntimeError"})
        self.assertEqual(set(saved["policies"]), {*DETERMINISTIC, *TINY})
        self.assertEqual(self.conn.request.call_count, 3)
        self.assertEqual(self.conn.close.call_count, 3)


if __name__ == "__main__":
    unittest.main()
