"""Synthetic evidence for the post-hoc ADR 0061 position split. No models or trial files."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from bystander_positions import analyze, positions, run


def fixture():
    turns = [""]*3 + ["Bo, near Cal, says Amy's vidlet holds 7 beads.",
                      "As Cal watches, Bo's vidlet holds 7 beads, Amy thinks."]
    groups = {"toy": [dict(people=["Amy", "Bo", "Cal"], turns=turns)]}
    scores = {}
    for method in ("late", "separate"):
        paths = {}
        for memory in ("present", "absent"):
            for version in ("original", "lower"):
                who = None if method == "late" else ("cal" if version == "lower" else "bo")
                paths[f"{memory}_{version}"] = dict(people=[who, "amy"], first=who == "bo",
                                                    reverse=memory == "present")
        hits = 0 if method == "late" else 2
        scores[method] = dict(rows={"toy1": paths}, counts=dict(exact=2+hits, observer=hits, wrong_names=hits))
    return groups, scores


class BystanderPositionTests(unittest.TestCase):
    def test_authored_roles_define_position_even_on_wrong_names_and_declines(self):
        groups, scores = fixture()
        result = analyze(groups, scores)
        self.assertEqual(result["total"]["families"], 1)
        self.assertEqual(result["total"]["authored_reports"], 2)
        self.assertEqual(result["total"]["distinct_texts"], 4)
        self.assertEqual(result["total"]["presentations"], 8)
        between, outside = (result["positions"][k] for k in ("between", "outside"))
        self.assertEqual(between["late"]["unattributed"], 4)
        self.assertEqual(between["transitions"], {"unattributed_to_bystander": 2, "unattributed_to_exact": 2})
        self.assertEqual(between["transition_texts"], {"unattributed_to_bystander": 1, "unattributed_to_exact": 1})
        self.assertEqual(outside["separate"]["correct_speaker_inexact"], 2)
        self.assertEqual(result["by_author"]["toy"]["between"], between)
        self.assertEqual(result["by_case"]["original"]["between"]["separate"]["exact"], 2)
        self.assertEqual(result["by_case"]["lower"]["between"]["separate"]["bystander"], 2)
        self.assertEqual(result["by_memory"]["absent"]["outside"]["late"]["exact"], 0)
        self.assertEqual(result["by_memory"]["present"]["outside"]["late"]["exact"], 2)
        self.assertTrue(all(r["between"] == (r["step"] == "first") for r in result["rows"]))

    def test_punctuation_counts_as_tokens_and_ambiguous_positions_are_rejected(self):
        case = fixture()[0]["toy"][0]
        self.assertEqual(positions(case, 0), dict(speaker=0, bystander=3, verb=5, between=True))
        case["turns"][3] = "Amy's vidlet holds 7 beads, says Cal's friend Bo."
        self.assertTrue(positions(case, 0)["between"])
        for text in ("Bo says Amy's vidlet holds 7 beads.", "Cal tells Bo that Cal says Amy was right.",
                     "Bo says Amy says Cal was right."):
            case["turns"][3] = text
            with self.assertRaises(ValueError):
                positions(case, 0)

    def test_lowercase_authored_text_is_counted_once_but_all_presentations_are_retained(self):
        groups, scores = fixture()
        lines = groups["toy"][0]["turns"]
        lines[3] = lines[3].lower()
        counts = analyze(groups, scores)["positions"]["between"]
        self.assertEqual((counts["authored_reports"], counts["distinct_texts"], counts["presentations"]),
                         (1, 1, 4))

    def test_unpaired_or_inconsistent_evidence_fails(self):
        groups, scores = fixture()
        paths = scores["separate"]["rows"]["toy1"]
        record = paths.pop("present_lower")
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            analyze(groups, scores)
        paths["present_lower"] = record
        record["first"] = True
        with self.assertRaisesRegex(ValueError, "expected speaker"):
            analyze(groups, scores)
        record["first"] = False
        scores["late"]["counts"]["exact"] += 1
        with self.assertRaisesRegex(ValueError, "saved late"):
            analyze(groups, scores)

    def test_explicit_decisions_must_match_the_saved_turn_and_speaker(self):
        groups, scores = fixture()
        path = scores["separate"]["rows"]["toy1"]["present_lower"]
        expected = groups["toy"][0]["turns"][3].lower()
        for actual, speaker in ((expected.upper(), "cal"), (expected, "bo")):
            path["rows"] = {"first": dict(decision=dict(claim=dict(text=actual, speaker=speaker)))}
            with self.assertRaisesRegex(ValueError, "transcript"):
                analyze(groups, scores)

    def test_only_the_paired_case_digest_is_accepted_and_both_inputs_are_fingerprinted(self):
        groups, scores = fixture()
        cases, source = Mock(), Mock()
        text = json.dumps(groups)
        cases.read_text.return_value = text
        digest = sha256(text.encode()).hexdigest()
        trial = json.dumps(dict(cases_sha256_lf=digest, scores=scores))
        source.read_text.return_value = trial
        result = run(cases, source)
        self.assertEqual(result["source_sha256_lf"], sha256(trial.encode()).hexdigest())
        self.assertEqual(result["cases_sha256_lf"], digest)
        cases.read_text.return_value = text+" "
        with self.assertRaisesRegex(ValueError, "Cases"):
            run(cases, source)
