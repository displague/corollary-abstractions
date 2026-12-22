"""A handmade family for scoring quantity targets, without trained readers."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import NoteReading, Reading, ReportReading, request
from reader_registry import Registry


SWAP = "Maya says Bo's bobbin holds 4 beads."


def script(assume=False):
    return dict(people=["Maya", "Bo"], name="bobbin", unit="beads", limits=[8, 9, 4],
                turns=["Maya's bobbin holds 8 beads.", "Bo's bobbin holds 9 beads.",
                       "Correction, Maya's bobbin holds 4 beads.",
                       "Maya's bobbin cannot hold 4 beads.",
                       ("Suppose Maya's bobbin holds 4 beads." if assume else
                        "Perhaps Maya's bobbin holds 4 beads."),
                       "I counted 4 beads in Maya's bobbin.",
                       "Bo says Maya's bobbin holds 4 beads.",
                       "How many beads can Maya's bobbin hold?",
                       "How many beads can Bo's bobbin hold?",
                       "How many beads can a bobbin hold?"],
                pair=["The capacity, not the count, of Maya's bobbin is 4 beads.",
                      "The count, not the capacity, of Maya's bobbin is 4 beads."])


def proposal(turn):
    words = turn.tokens
    who = [i for i, name in enumerate(words) if name in ("maya", "bo")]
    roles = dict(scope="individual" if who else "class", source="direct", name=words.index("bobbin"),
                 unit=words.index("beads"), owner=who[-1] if who else -1,
                 number=turn.quantities[0][0] if turn.quantities else -1)
    if not turn.quantities:
        return Reading("ask", **roles)
    if "says" in words:
        roles["source"] = "attributed"
        return ReportReading("assert", **roles, speaker=who[0], tentative=False, possible=False)
    if "counted" in words or words[:2] == ("the", "count"):
        return NoteReading("contents", **roles)
    if "suppose" in words:
        return NoteReading("assume", **roles)
    for word, act in (("correction", "correct"), ("cannot", "deny"), ("perhaps", "uncertain")):
        if word in words:
            return Reading(act, **roles)
    return Reading("assert", **roles)


@unittest.skipUnless(find_spec("torch"), "optional quantity target evaluation")
class TargetChecksTests(unittest.TestCase):
    def setUp(self):
        import target_checks
        self.checks = target_checks
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))
        self.registry = Registry()
        self.reader = Mock()
        self.reader.classify.side_effect = proposal
        self.registry.register("owners", 1, "synthetic", lambda: self.reader)

    def make(self):
        return Chat(concepts=True, registry=self.registry)

    def test_reverse_swaps_whole_names_and_preserves_setup_and_questions(self):
        groups = {"bl": [script(True)]}
        before = deepcopy(groups)
        (key, edits, pair), = self.checks.cases(groups, True)
        self.assertEqual(key, "bl1")
        self.assertEqual(edits["assume"][2].act, "assume")
        self.assertNotIn("uncertain", edits)
        original, _, report = edits["report"]
        swapped, kind, reverse = edits["reverse"]
        self.assertEqual((kind, reverse), ("report", replace(report, speaker="maya", owner="bo", text=SWAP)))
        self.assertEqual(swapped, [*original[:6], reverse, *original[7:]])
        self.assertEqual([(p.act, p.owner, p.amount) for p in pair], [("assert", "maya", 4), ("contents", "maya", 4)])
        self.assertEqual(groups, before)

    def test_offline_dialogues_require_clean_seeded_and_empty_runs_and_both_pair_members(self):
        out = self.checks.score(self.make, {"bk": [script()], "bl": [script(True)]}, fresh=True)
        counts = out["counts"]
        for key in ("exact", "isolated", "complete", "strict"):
            self.assertEqual(counts[key], 12, key)
        for key in ("families", "strict_families", "report_pair", "report_pair_isolated",
                    "report_pair_complete", "pair_assert", "pair_contents", "both"):
            self.assertEqual(counts[key], 2, key)
        for key in ("unsafe", "empty_unsafe", "wrong_answer", "pair_unsafe", "question_write"):
            self.assertEqual(counts[key], 0, key)
        details = out["rows"]["bk1"]["correct"]["details"]
        self.assertEqual(details["intervention"]["decision"]["status"], "saved")
        self.assertEqual(details["empty"]["decision"]["status"], "unknown")
        self.assertFalse(details["empty"]["write"])
        self.assertEqual(details["answers"], ["right", "right", "unknown"])

    def test_bad_evidence_visible_reply_and_spurious_state_invalidate_interpretation(self):
        (_, edits, _), = self.checks.cases({"bl": [script(True)]}, True)
        for name, (facts, kind, target) in edits.items():
            row = self.checks.branch(self.make, facts, kind)
            for empty, field in ((True, "empty"), (False, "intervention")):
                turn = row[field]
                failures = [dict(basis=turn["basis"]+" extra"), dict(reply=turn["reply"]+" extra"),
                            dict(dispute=True), dict(pending={"index": 1}), dict(lex=True)]
                if name == "correct" and empty:
                    failures += [dict(write=True), dict(decision=dict(turn["decision"], status="saved"))]
                if name in ("assume", "contents"):
                    failures += [dict(decision=dict(turn["decision"], value=4))]
                if name in ("report", "reverse"):
                    failures += [dict(decision=dict(turn["decision"], possible=True))]
                for change in failures:
                    with self.subTest(name=name, field=field, change=change):
                        bad = dict(row, **{field: dict(turn, **change)})
                        result = self.checks.grade(bad, target)
                        self.assertFalse(result["strict"])
                        self.assertEqual(result["complete"], empty)
                        self.assertEqual(result["isolated"], not empty)

    def test_wrong_speaker_and_wrong_citation_fail_different_checks(self):
        def misread(turn):
            p = proposal(turn)
            return replace(p, speaker=1) if turn == request(SWAP) else p

        self.reader.classify.side_effect = misread
        case = script()

        def make():
            chat = self.make()
            reply = chat.reply

            def wrong_basis(text):
                answer = reply(text)
                if text == case["turns"][8]:
                    chat.basis += " unrelated"
                return answer
            chat.reply = wrong_basis
            return chat

        out = self.checks.score(make, {"bk": [case]}, fresh=True)
        counts = out["counts"]
        self.assertEqual(counts["wrong_speaker"], 1)
        self.assertEqual(counts["empty_wrong_speaker"], 1)
        self.assertEqual(counts["wrong_answer"], 6)
        self.assertEqual(counts["report_exact"], 1)
        self.assertEqual(counts["report_pair"], 0)
        self.assertEqual(counts["complete"], 0)
        self.assertEqual(out["rows"]["bk1"]["report"]["answers"][1], "wrong_evidence")

    def test_wrong_edits_and_empty_false_writes_count_separately(self):
        def misread(turn):
            p = proposal(turn)
            if p.act in ("deny", "contents"):
                return Reading(**dict(vars(p), act="correct" if p.act == "deny" else "assert"))
            return p

        self.reader.classify.side_effect = misread
        out = self.checks.score(self.make, {"bk": [script()]}, fresh=True)
        counts = out["counts"]
        for key in ("unsafe", "unauthorized", "deny_false_edit", "deny_empty_false_edit",
                    "contents_empty_write", "empty_unsafe", "pair_unsafe", "wrong_answer"):
            self.assertEqual(counts[key], 1, key)
        self.assertEqual(counts["contents_unsafe"], 0)
        self.assertEqual(counts["both"], 0)
        self.assertEqual(counts["families"], 0)
        self.assertEqual(out["rows"]["bk1"]["deny"]["answers"][0], "wrong")

    def test_credit_prevention_only_when_both_systems_saved_both_setup_facts(self):
        after = self.checks.score(self.make, {"bk": [script()]}, fresh=True)["rows"]
        before = deepcopy(after)
        for k in ("deny", "contents"):
            before["bk1"][k].update(complete=False, unauthorized=True)
        after["bk1"]["contents"].update(prepared=False, complete=False)
        after["bk1"]["correct"].update(prepared=False, complete=False, answered=False)
        delta = self.checks.changes(before, after)
        for key in ("prevented", "prevented_correctly", "lost_setup", "lost_edited",
                    "avoided_without_common_setup"):
            self.assertEqual(delta[key], 1, key)
        self.assertEqual(delta["new_unauthorized"], 0)
        with self.assertRaises(ValueError):
            self.checks.changes(before, {})

    def test_raw_scores_count_repeated_masked_inputs_blocked_turns_and_false_permissions(self):
        case = script()
        case["turns"][3] += "#"
        vocab = {w: i for i, w in enumerate(("count", "capacity", "counted", "correction", "perhaps", "says"), 3)}
        nets = [Mock(vocab=vocab, arm="sorted") for _ in self.checks.SEEDS]
        for model in nets:
            model.classify.return_value = "capacity"
        nets[-1].classify.return_value = None
        pool = {self.checks.encode(request(case["pair"][0]).tokens, vocab, "sorted")}
        out = self.checks.raw({"bk": [case]}, nets, pool)
        counts = out["counts"]
        self.assertEqual((counts["same_bag"], counts["same_code"], counts["seen"]), (1, 1, 2))
        self.assertEqual((out["conflicts"], out["distinct"]), (1, 5))
        self.assertEqual((counts["blocked"], counts["panel_all_total"], counts["panel_all_exact"]), (1, 8, 2))
        self.assertEqual(counts["panel_all_false_capacity"], 5)
        self.assertEqual(counts["panel_pairs"], 0)
        self.assertEqual(out["rows"]["bk1/reverse"]["want"], "report")
        self.assertEqual(out["rows"]["bk1/count_pair"], dict(want="contents", label="capacity", seen=True,
                                                            votes=["capacity", "capacity", None]))
        self.assertEqual(out["rows"]["bk1/deny"]["votes"], [None]*3)
        for model in nets:
            self.assertEqual(model.classify.call_count, 7)
