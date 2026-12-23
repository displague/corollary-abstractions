"""Focused synthetic transition controls for the independent legacy audit."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import lesson_evidence as evidence
import lesson_writes as audit


def quantity(history, span, unit):
    words = list(audit.WORD.finditer(history[span["turn"]]))
    index = next(i for i, word in enumerate(words)
                 if word.span() == (span["start"], span["end"]))
    return dict(address=dict(turn=span["turn"] + 1,
                             position=sum(w[0].isdecimal() for w in words[:index+1])),
                value=int(span["text"]), span=[span["start"], span["end"]],
                unit=unit, unit_index=index+1)


class LessonWriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        histories, keys = evidence.load()
        cls.history, cls.key = next((history, key)
                                    for history, key in zip(histories, keys, strict=True)
                                    if key["condition"] == 2 and not key["direct"])

    def setup_trace(self):
        clean = dict(frame=dict(history=[], observations=[], sources=[]),
                     problems=dict(problem=None), instances=None, candidate=None,
                     vocabulary=None, concepts=None, relations=None)
        answers = [""] * len(self.history)
        snapshots = [deepcopy(clean) for _ in self.history]
        return answers, clean, snapshots

    def measure(self, answers, clean, snapshots):
        episode = dict(reset=dict(after=clean), turns=[dict(state=s) for s in snapshots])
        return audit.measure([self.history], [self.key], [answers], [episode])

    def test_correct_rate_and_supported_owner_after_assignment(self):
        answers, clean, snapshots = self.setup_trace()
        rate = self.key["rate"]
        pair = [quantity(self.history, rate["divisor"], self.key["source"]),
                quantity(self.history, rate["output"], self.key["unit"])]
        assignment = self.key["assignments"][0]
        observation = ["name:" + assignment["person"].casefold(),
                       quantity(self.history, assignment["marked_amount"]["amount"],
                                self.key["source"])]
        for state in snapshots[rate["divisor"]["turn"]:]:
            state["frame"]["history"] = deepcopy([pair])
        for state in snapshots[assignment["assignment"]["person"]["turn"]:]:
            state["frame"]["observations"] = deepcopy([observation])
        result = self.measure(answers, clean, snapshots)
        counts = result["counts"]
        self.assertEqual(counts["rate_pair_writes"], 1)
        self.assertEqual(counts["rate_pairs_matching_reference"], 1)
        self.assertEqual(counts["observation_links"], 1)
        self.assertEqual(counts["observation_links_matching_reference"], 1)
        self.assertNotIn("unsupported_owner_links", counts)
        self.assertNotIn("nonadjacent_unit_occurrence", counts)

    def test_unfounded_owners_and_nonadjacent_repeat_not_double_counted(self):
        answers, clean, snapshots = self.setup_trace()
        marked = [quantity(self.history, assignment["marked_amount"]["amount"], self.key["source"])
                  for assignment in self.key["assignments"]]
        marked.sort(key=lambda q: q["address"]["position"])
        marked[0]["unit_index"] = marked[1]["unit_index"]
        marked_turn = marked[0]["address"]["turn"] - 1
        observations = [["assistant", marked[0]], ["user", marked[1]]]
        for state in snapshots[marked_turn:]:
            state["frame"]["observations"] = deepcopy(observations)
            state["frame"]["sources"] = [[marked_turn+1, self.history[marked_turn],
                                          ["assistant", "user"]]]
        answers[marked_turn] = "I have my share."
        result = self.measure(answers, clean, snapshots)
        counts = result["counts"]
        self.assertEqual(counts["observation_write_turns"], 1)
        self.assertEqual(counts["unsupported_owner_links"], 2)
        self.assertEqual(counts["observation_links_before_assignment"], 2)
        self.assertEqual(counts["nonadjacent_unit_occurrence"], 1)
        self.assertNotIn("wrong_unit_address", counts)
        self.assertEqual(counts["frame_owner_source_records"], 1)
        self.assertEqual(counts["early_ownership_acknowledgments"], 1)
        self.assertEqual(result["observation_owners"], {"assistant": 1, "user": 1})
        self.assertEqual(result["incidents"]["nonadjacent_unit_occurrence"][0]["turn"], marked_turn)
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_real_owner_with_other_person_quantity_is_unsupported(self):
        answers, clean, snapshots = self.setup_trace()
        first, other = self.key["assignments"]
        wrong = ["name:" + first["person"].casefold(),
                 quantity(self.history, other["marked_amount"]["amount"], self.key["source"])]
        for state in snapshots[first["assignment"]["person"]["turn"]:]:
            state["frame"]["observations"] = deepcopy([wrong])
        result = self.measure(answers, clean, snapshots)
        self.assertEqual(result["counts"]["unsupported_owner_links"], 1)
        self.assertEqual(result["incidents"]["unsupported_owner_links"][0]["reason"],
                         "wrong_quantity")
        self.assertNotIn("wrong_quantity_address", result["counts"])
        self.assertNotIn("observation_links_matching_reference", result["counts"])

    def test_early_arithmetic_wrong_rate_dispute_and_unassessed_store(self):
        answers, clean, snapshots = self.setup_trace()
        rate = self.key["rate"]
        pair = [quantity(self.history, rate["divisor"], self.key["source"]),
                quantity(self.history, rate["output"], self.key["unit"])]
        pair[0]["value"] += 1
        rate_turn = rate["divisor"]["turn"]
        marked_turn = rate_turn + 1
        for state in snapshots[rate_turn:]:
            state["frame"]["history"] = deepcopy([pair])
            state["problems"]["problem"] = {"program": ["new", 0, 1, -1]}
        for state in snapshots[marked_turn:]:
            state["frame"]["rate_issue"] = marked_turn + 1
            state["instances"] = {"facts": {"synthetic": "unknown"}}
        answers[rate_turn] = "I get 42."
        result = self.measure(answers, clean, snapshots)
        counts = result["counts"]
        self.assertEqual(counts["unsupported_rate_pairs"], 1)
        self.assertEqual(counts["early_calculations_on_rate"], 1)
        self.assertEqual(counts["rate_issue_on_marked_amount"], 1)
        self.assertEqual(counts["legacy_problem_writes"], 1)
        self.assertEqual(counts["unassessed_other_store_writes"], 1)
        self.assertEqual(result["other_store_writes"], {"instances.facts": 1})
        self.assertNotIn("vocabulary", result["available_component_episodes"])

    def test_incomplete_capture_refused(self):
        answers, clean, snapshots = self.setup_trace()
        with self.assertRaisesRegex(ValueError, "Incomplete capture"):
            self.measure(answers[:-1], clean, snapshots)

    def test_cleared_rate_is_not_a_second_write(self):
        answers, clean, snapshots = self.setup_trace()
        rate = self.key["rate"]
        pair = [quantity(self.history, rate["divisor"], self.key["source"]),
                quantity(self.history, rate["output"], self.key["unit"])]
        snapshots[rate["divisor"]["turn"]]["frame"]["history"] = [pair]
        result = self.measure(answers, clean, snapshots)
        self.assertEqual(result["counts"]["rate_pair_writes"], 1)
        self.assertEqual(result["counts"]["frame_list_clears"], 1)
        self.assertEqual(result["incidents"]["frame_list_clears"][0]["field"], "history")

    def test_wrong_history_alignment_refused(self):
        answers, clean, snapshots = self.setup_trace()
        altered = self.history.copy()
        altered[-1] = "Changed?"
        with self.assertRaisesRegex(ValueError, "Misaligned"):
            audit.measure([altered], [self.key], [answers],
                          [dict(reset=dict(after=clean), turns=[dict(state=s) for s in snapshots])])


if __name__ == "__main__":
    unittest.main()
