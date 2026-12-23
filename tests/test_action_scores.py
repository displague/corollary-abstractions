"""Check the compact receipt on the sealed independent capture."""
import copy
import json
from pathlib import Path
import unittest

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import action_scores as scores
import action_study as study


class SealedCapture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        report = json.loads(study.REPORT.read_bytes())
        capture = report["evidence"]["paired"]["capture"]
        raw = study.scores()["paired"]
        cls.raw = scores.unpack(raw["scores"])
        cls.expected = capture["proposals"]["inquiry"]["projection_sha256"]
        cls.raw_digest = raw["raw_sha256"]
        cls.histories = study.inputs("paired")

    def test_roundtrip(self):
        compact = json.dumps(scores.pack(self.raw), separators=(",", ":"))
        recovered = scores.unpack(json.loads(compact))
        self.assertEqual(recovered, self.raw)
        self.assertEqual(scores.digest(recovered), self.raw_digest)
        self.assertLess(len(compact), len(json.dumps(self.raw)) // 4)

    def test_replay(self):
        actual, headers = scores.replay(self.histories, self.raw)
        self.assertEqual(actual, self.expected)
        self.assertEqual(len(headers), len(self.histories))
        self.assertEqual(headers[0], ";".join(
            f"{item['turn']},{item['ordered_bits']},{item['anonymous_bits']}"
            for item in self.raw[0]))

    def test_reject_changed_capture(self):
        for mutate in (
            lambda x: x["native"][0]["source"][0]["address"].__setitem__(1, 99),
            lambda x: x["native"][0].__setitem__("seed", 99),
            lambda x: x["native"][0]["logits"].__setitem__(0, 1000.0),
            lambda x: x["native"][0].__setitem__("backend", "torch"),
            lambda x: x.__setitem__("ordered_bits", -1),
        ):
            rows = copy.deepcopy(self.raw[:1])
            mutate(rows[0][0])
            with self.assertRaises(ValueError):
                scores.replay(self.histories[:1], rows)

    def test_unsupported_event_requires_exact_source_and_reason(self):
        for text, reason in [("Jo’s coat", "non_ascii"), ("a"*601, "character_limit"),
                             ("a "*96, "token_limit"), ("", "empty")]:
            item = dict(schema="event-proposals-v1", source_id=study.digest(text),
                        mode="pos", status="unsupported", reason=reason,
                        seeds=[], token_addresses=[])
            self.assertEqual(study.event_spans(text, item, ["pin"]), [])
            for changes in [dict(reason="other"), dict(status="ok"), dict(seeds=[{}]),
                            dict(token_addresses=[{}]), dict(source_id=study.digest("other"))]:
                with self.assertRaises(ValueError):
                    study.event_spans(text, {**item, **changes}, ["pin"])
        with self.assertRaises(ValueError):
            study.event_spans("valid", dict(item, source_id=study.digest("valid")), ["pin"])

    def test_non_ascii_prefix_keeps_full_utf8_address(self):
        # The older inquiry reader declines this source. Its exact text is
        # still part of the question address and cannot be re-escaped.
        history = ["Jo’s coat", "How many?", "Why?"]
        item = dict(turn=0, status="unsupported",
                    source=study.digest([history[:1], 0]),
                    query=study.digest([history[:2], 1]))
        self.assertEqual(scores.replay([history], [[item]]), (study.digest([[item]]), [""]))
        item["query"] = study.digest([["Jo's coat", history[1]], 1])
        with self.assertRaises(ValueError):
            scores.replay([history], [[item]])

    def test_unsupported(self):
        histories = [["", "How many?", "Why?"]]
        item = dict(turn=0, status="unsupported",
                    source=scores.digest([histories[0][:1], 0]),
                    query=scores.digest([histories[0][:2], 1]))
        rows = [[item]]
        self.assertEqual(scores.unpack(json.loads(json.dumps(scores.pack(rows)))), rows)
        self.assertEqual(scores.replay(histories, rows), (scores.digest(rows), [""]))


if __name__ == "__main__":
    unittest.main()
