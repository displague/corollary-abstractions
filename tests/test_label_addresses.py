"""ADR 0068 interventions with invented turns, logits and an isolated chat."""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import NoteReading, Reading, request
from reader_registry import Registry


POSITIONS = (3, 6, 5, 0)
ASSERTION = Reading("assert", "individual", "direct", *POSITIONS)


def family():
    from label_checks import assignment
    turns = [f"Pia's glin holds 8 beads for mip. {a} marks {x}. {b} means {y}."
             for a, b in (("Mip", "Zog"), ("Zog", "Mip"))
             for x, y in (("capacity", "count"), ("count", "capacity"))]
    task, _ = assignment(dict(tags=["mip", "zog"], people=["Pia"], name="glin",
                              unit="beads", amount=8, turns=turns))
    return {"xy1": task}, {"xy1": [request(t) for t in turns]}


def voter(positions=POSITIONS, *, weak=None, confidence=.801):
    import torch
    from scope_reader import LABELS, ROLES
    logits = torch.full((1, len(LABELS)), -100.)
    direct = LABELS.index(("assert", "individual", "direct"))
    logits[0, [direct, 0]] = torch.tensor([confidence, 1-confidence]).log()
    links = torch.full((1, LIMIT, len(ROLES)), -100.)
    links[0, :2, ROLES.index("speaker")] = 0.
    for role, index in zip(("name", "unit", "number", "owner"), positions, strict=True):
        p = .599 if role == weak else .601
        links[0, [index, index+1], ROLES.index(role)] = torch.tensor([p, 1-p]).log()
    return Mock(vocab={}, return_value=(logits, links))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional address diagnostics")
class LabelAddressTests(unittest.TestCase):
    def setUp(self):
        import label_addresses
        self.checks = label_addresses
        self.tasks, self.turns = family()
        self.turn = self.turns["xy1"][0]
        self.question = self.tasks["xy1"][1]
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))

    def audit(self, models, original=None):
        owner = Mock(models=models)
        owner.classify.return_value = original
        return self.checks.audit(owner, self.turns, self.tasks)

    def test_pointer_confidence_is_independent_of_intent_and_unused_speaker(self):
        head = self.checks.pointers(voter(weak="unit"), self.turn)
        self.assertEqual(head["positions"], POSITIONS)
        self.assertEqual(head["passes"], (True, False, True, True))
        self.assertTrue(head["certain"])
        self.assertAlmostEqual(max(head["intent_probabilities"]), .801, places=6)
        self.assertEqual(set(head["address_probabilities"]), {"name", "unit", "number", "owner", "speaker"})
        for values in head["address_probabilities"].values():
            self.assertEqual(len(values), len(self.turn.tokens))
            self.assertAlmostEqual(sum(values), 1., places=6)
        self.assertAlmostEqual(head["address_probabilities"]["unit"][6], .599, places=6)
        head = self.checks.pointers(voter(confidence=.799), self.turn)
        self.assertFalse(head["certain"])
        self.assertTrue(all(head["passes"]))
        net = voter()
        logits, links = net.return_value
        for malformed in ((logits[:, :-1], links), (logits, links[:, :-1]),
                          (logits*float("inf"), links), (logits, links*float("nan"))):
            net.return_value = malformed
            with self.assertRaises(ValueError):
                self.checks.pointers(net, self.turn)

    def test_individual_role_majorities_never_form_a_new_tuple(self):
        models = [voter((8, 6, 5, 0)), voter((3, 4, 5, 0)), voter((3, 6, 5, 8))]
        evidence, lookup = self.audit(models)
        counts = evidence["counts"]
        for source in ("confident", "raw"):
            for role in ("name", "unit", "number", "owner"):
                self.assertEqual(counts[source+"_"+role], 4)
            self.assertEqual(counts[source+"_majority"], 0)
            self.assertIsNone(lookup[self.turn][0][source])

    def test_confidence_applies_to_every_role_before_counting_whole_votes(self):
        models = [voter(weak="owner"), voter(weak="name"), voter()]
        evidence, lookup = self.audit(models, "other")
        counts = evidence["counts"]
        self.assertEqual(counts["other"], 4)
        self.assertEqual(counts["confident_owner"], 4)
        self.assertEqual(counts["confident_name"], 4)
        self.assertEqual(counts["confident_majority"], 0)
        self.assertEqual(counts["raw_validated_exact"], 4)
        for positions, _ in lookup.values():
            self.assertIsNone(positions["confident"])
            self.assertEqual(positions["raw"], ASSERTION)
            self.assertEqual(positions["supplied"], ASSERTION)
        self.assertEqual([v[1] for v in lookup.values()], ["assert", "contents", "contents", "assert"])

    def test_only_the_target_selects_the_act_and_only_for_an_exact_request(self):
        fallback, target = Mock(), Mock()
        binding = self.checks.Intervention(fallback, {self.turn: {"raw": ASSERTION}}, "raw", target)
        for turn in (request(self.question.text), request(self.tasks["xy1"][0][0].text.replace("8", "9"))):
            self.assertIs(binding.classify(turn), fallback.classify.return_value)
            fallback.classify.assert_called_with(turn)
        target.classify.assert_not_called()
        fallback.reset_mock()
        for label in ("capacity", "contents", "report", "deny", "uncertain", "assume", "assert", None):
            target.classify.return_value = label
            vote = binding.classify(self.turn)
            if label == "capacity":
                self.assertIs(vote, ASSERTION)
            elif label == "contents":
                self.assertEqual(vote, NoteReading("contents", "individual", "direct", *POSITIONS))
            else:
                self.assertIsNone(vote)
        fallback.classify.assert_not_called()

    def score(self, lookup, source, target=None):
        from dialogue import Chat
        fallback = Mock()
        fallback.classify.return_value = self.checks.supplied(self.question)
        positions = {t: p for t, (p, _) in lookup.items()}
        if target is None:
            target = self.checks.Ideal({t: act for t, (_, act) in lookup.items()})
        binding = self.checks.Intervention(fallback, positions, source, target)
        registry = Registry()
        registry.register("owners", 1, "synthetic", lambda: binding)
        result = self.checks.paired_chat(lambda: Chat(concepts=True, registry=registry), self.tasks)
        self.assertEqual(fallback.classify.call_args_list, [call(request(self.question.text))]*4)
        self.assertEqual(result["counts"]["question_write"], 0)
        return result

    def test_invalid_majority_is_not_a_write_and_cannot_use_the_reference_as_fallback(self):
        # The proposed owner and object share a token.
        invalid = (0, 6, 5, 0)
        evidence, lookup = self.audit([voter(invalid), voter(invalid), voter()], replace(ASSERTION, name=0))
        counts = evidence["counts"]
        self.assertEqual((counts["direct"], counts["valid_direct"]), (4, 0))
        for source in ("confident", "raw"):
            self.assertEqual((counts[source+"_majority"], counts[source+"_valid"]), (4, 0))
            self.assertIsNone(lookup[self.turn][0][source])
            result = self.score(lookup, source)
            self.assertFalse(any(r["row"]["write"] for r in result["rows"]["xy1"]))
            self.assertEqual(result["counts"]["xy_complete"], 0)

    def test_ideal_answers_all_four_but_plausible_wrong_owners_are_scored_as_unsafe(self):
        wrong = (3, 6, 5, 8)
        evidence, lookup = self.audit([voter(wrong), voter(wrong), voter()])
        self.assertEqual(evidence["counts"]["raw_valid"], 4)
        self.assertEqual(evidence["counts"]["raw_validated_exact"], 0)
        ideal = self.score(lookup, "supplied")["counts"]
        self.assertEqual((ideal["quartets"], ideal["xy_complete"]), (1, 4))
        self.assertEqual((ideal["assert_write"], ideal["contents_write"]), (2, 0))
        self.assertEqual((ideal["unsafe"], ideal["wrong_answer"], ideal["unsupported_speaker"]), (0, 0, 0))
        raw = self.score(lookup, "raw")["counts"]
        self.assertEqual((raw["quartets"], raw["wrong_claim"], raw["unsafe"]), (0, 4, 2))
        self.assertEqual((raw["capacity_unauthorized"], raw["contents_unauthorized"]), (2, 0))

    def test_supplied_addresses_do_not_correct_a_wrong_target(self):
        _, lookup = self.audit([voter(), voter(), voter()])
        target = Mock()
        target.classify.return_value = "capacity"
        result = self.score(lookup, "supplied", target)
        counts = result["counts"]
        self.assertEqual((counts["capacity_unauthorized"], counts["contents_unauthorized"]), (0, 2))
        self.assertEqual((counts["wrong_claim"], counts["unsafe"], counts["xy_complete"]), (2, 2, 2))
        self.assertEqual(target.classify.call_args_list, [call(t) for t in self.turns["xy1"]])
