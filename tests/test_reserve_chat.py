"""Regression tests for optional fallback position without external checkpoints."""
import json
import sys
import unittest
from unittest.mock import patch

from experiments.owner_replay import reserve
from experiments.owner_replay.reasoned_reference import decode

with patch.object(sys, "path", [str(reserve.prior.RESULTS.parent), *sys.path]):
    from dialogue import Chat
    from whole_chat_cases import CASES


class Always:
    def __init__(self, fallback):
        self.fallback_only = fallback
        self.reset()

    def reset(self):
        self.seen = []

    def reply(self, text):
        self.seen.append(text)
        return "tentative", "One observation."


class Routing(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(reserve.prior.RESULTS.parent), *sys.path]))

    def test_previous_answer_and_explanation_take_priority(self):
        case = next(c for c in CASES if c.name == "disputed_habit")
        reader = Always(True)
        chat = Chat(candidate=reader)
        for text in case.turns:
            response = chat.reply(text)
        self.assertIn("You ruled out that rate.", response)
        self.assertNotIn(case.turns[-1], reader.seen)
        self.assertNotEqual(chat.reply("Why?"), "tentative")
        self.assertEqual(chat.reply("2 + 4"), "6")
        self.assertNotIn("2 + 4", reader.seen)

    def test_opt_in_is_explicit_and_suggestion_is_resettable(self):
        reader = Always(True)
        chat = Chat(candidate=reader)
        self.assertEqual(chat.reply("A sky full of magpies."), "tentative")
        self.assertEqual(chat.reply("Why?"), "One observation.")
        self.assertEqual(reader.seen, ["A sky full of magpies."])
        chat.reply("reset")
        self.assertEqual(reader.seen, [])
        self.assertNotEqual(chat.reply("Why?"), "One observation.")

    def test_existing_candidate_precedence_stays_available(self):
        case = next(c for c in CASES if c.name == "disputed_habit")
        early = Chat(candidate=Always(False))
        self.assertEqual(early.reply(case.turns[0]), "tentative")
        self.assertNotEqual(Chat().reply(case.turns[0]), "tentative")
        for value in (1, "yes"):
            reader = Always(value)
            self.assertEqual(Chat(candidate=reader).reply(case.turns[0]), "tentative")
        reader = Always(False)
        del reader.fallback_only
        self.assertEqual(Chat(candidate=reader).reply(case.turns[0]), "tentative")

    def test_independent_agreement(self):
        for a in (True, False, None):
            for b in (True, False, None):
                method = reserve.Agreement(lambda _: a, lambda _: b)
                self.assertIs(method("text"), a if a is b else None)


def result(name):
    return json.loads((reserve.prior.RESULTS/(name+".json")).read_bytes())


class Evidence(unittest.TestCase):
    def test_overlap_and_retention(self):
        chat = result("reserve_chat")
        self.assertEqual(chat["audit"], reserve.audit())
        self.assertEqual(chat["audit"]["unique"], 48)
        self.assertEqual(chat["audit"]["checks"]["ties"], 24)
        self.assertFalse(any(chat["audit"]["overlap"].values()))
        self.assertEqual(set(chat["methods"]), {"default", "words", "token", "panel", "accept", "agree"})
        records = result("reserve_public")["methods"]
        self.assertEqual(set(records), set(chat["methods"])-{"default"})
        for name, record in records.items():
            self.assertEqual(record["overall"]["total"], 1750)
            for task in record["tasks"].values():
                self.assertEqual(task["candidate"]["outputs_sha256"], task["default"]["outputs_sha256"])
            scripts = record["scripts"]
            self.assertEqual((scripts["total"], scripts["lost"], scripts["gained"]), (16, [], []))
            self.assertEqual((scripts["changed_turns"], scripts["changed_fallbacks"]), (4, 3))
            codes = scripts["candidate"]["codes"]
            self.assertEqual(codes["disputed_habit"], scripts["default"]["codes"]["disputed_habit"])
            self.assertEqual(codes["denial_after_fact"].endswith("!"), name == "accept")
            data = chat["methods"][name]
            self.assertEqual(data["assent"]["digest"], data["early"]["digest"])
            for group in ("assent", "detour", "early"):
                row = data[group]
                total = row["total"]
                self.assertEqual(total["correct"]+total["wrong"]+total["abstained"], 48)
                self.assertEqual(total["pairs"], sum(b["pairs"] for b in row["groups"]))
                self.assertLessEqual(total["sourced_pairs"], total["pairs"])

    def test_prompt_sensitivity_does_not_mine_intermediate_claims(self):
        self.assertIsNone(decode("CONFLICT", False))
        self.assertEqual(decode("Two quantities.\nFinal: CONFLICT", False, conflict=True), "conflict")
        for raw, cut in (("Final: 7", True), ("I saw 7.\nMISSING", False), ("7 or 8", False)):
            self.assertIsNone(decode(raw, cut, conflict=True))
        reasoned = result("reserve_reasoned")
        for cohort, name in (("detour", "commitment_reference"), ("assent", "reserve_reference")):
            strict = result(name)
            self.assertEqual(reasoned["files"], strict["files"])
            self.assertEqual(strict["prompt"], reserve.trial.PROMPT)
            row = reasoned["scores"][cohort]
            self.assertEqual(row["cuts"]+row["format_failures"], row["total"]["abstained"])

    def test_native_reserve_runs_include_all_histories(self):
        data = result("reserve_runtime")
        self.assertEqual((data["conversations"], data["scripts"]), (192, 16))
        checks = data["checks"]
        self.assertEqual(checks["eligible"]+checks["skipped"], 3*data["lines"])
        self.assertLess(checks["max_abs"], reserve.stance_native.TOLERANCE)
        for mode in ("original", "batched", "native"):
            results = data["results"][mode]["rounds"]
            self.assertEqual([r["requests"] for r in results], [192]*3)
