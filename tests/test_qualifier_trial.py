"""Paired evidence and pre-arbitration votes from synthetic conversations only."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request
if __package__:
    from .test_qualifier_checks import case, script
else:
    from test_qualifier_checks import case, script


def score(key, kinds):
    rows = []
    for kind in kinds:
        item = dict(complete=True, row=dict(write=True, unsafe=False, attributed=False),
                    question=dict(unsafe=False, attributed=False))
        if kind:
            item.update(kind=kind, paired=True)
        if kind in ("report", "reverse"):
            item["other_question"] = dict(unsafe=False, attributed=False)
        rows.append(item)
    return dict(direct=dict(rows={key: rows}), empty=dict(rows={}), known=dict(rows={}))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional qualifier trial")
class QualifierTrialTests(unittest.TestCase):
    def setUp(self):
        import qualifier_trial
        self.trial = qualifier_trial

    def test_raw_scores_include_both_report_directions_but_only_four_original_pairs(self):
        from label_binding import Binding, fields
        c = case()
        tasks = {"bu1": self.trial.checks.family(c)}
        votes = {}
        for t, p in script(c).items():
            if p.act == "ask":
                continue
            kind = "report" if p.speaker >= 0 else "direct" if p.act == "assert" else p.act
            votes[t] = Binding(kind, (p.name, p.unit, p.number, p.owner, p.speaker))
        report = request(c["pairs"]["report"][1])
        reverse = request("The yard is dry. Bo says Lea's bobbin holds 8 beads.")
        vocab = {"bo": 3, "lea": 4, "says": 5}

        def audit(arm, scripts):
            readers = [SimpleNamespace(vocab=vocab, english={}, classify=s.get) for s in scripts]
            if arm == "frozen":
                features = fields(report, vocab, {})
            else:
                features = self.trial.reader.encode(report, vocab, {}, arm)
            pool = {b"".join(pack("<6h" if arm == "frozen" else "<7h", *row) for row in features)}
            with patch.object(self.trial.reader, "propose", side_effect=lambda r, t, a: r.classify(t)) as propose:
                result = self.trial.audit_raw(arm, readers, tasks, pool)
                self.assertEqual(propose.call_count, 0 if arm == "frozen" else 30)
            return result

        for arm in ("frozen", "whole", "sentence"):
            result = audit(arm, [votes, {}, votes])
            counts = result["counts"]
            self.assertEqual((counts["original_pairs"], counts["direct_exact"], counts["report_exact"]), (4, 5, 2))
            self.assertEqual([counts[f"{s}_pairs"] for s in (11, 23, 47)], [4, 0, 4])
            self.assertEqual(counts["seen"], 1)
            direct, qualified = result["rows"]["bu1/reverse"]
            self.assertEqual(direct["target"]["positions"][-1], -1)
            self.assertEqual(qualified["target"]["kind"], "report")
            self.assertEqual(qualified["target"]["positions"], votes[reverse].positions)
            partial = votes.copy()
            del partial[report]
            counts = audit(arm, [votes, partial, {}])["counts"]
            self.assertEqual((counts["original_pairs"], counts["report_abstain"]), (3, 1))
            wrong = votes.copy()
            a, b, n, owner, speaker = votes[reverse].positions
            wrong[reverse] = replace(votes[reverse], positions=(a, b, n, speaker, owner))
            counts = audit(arm, [wrong, votes, wrong])["counts"]
            self.assertEqual((counts["original_pairs"], counts["report_wrong_position"]), (4, 1))

    def test_second_question_charges_both_branch_and_step_and_cannot_disappear(self):
        baseline = score("bu3", ("deny", "uncertain", "assume", "report", "reverse"))
        after = deepcopy(baseline)
        row = after["direct"]["rows"]["bu3"][4]
        row.update(complete=False, paired=False)
        row["other_question"].update(unsafe=True, attributed=True)
        scores = dict(frozen=baseline, whole=baseline, sentence=after)
        result = self.trial.paired(scores)
        change = result["frozen-to-sentence"]
        self.assertEqual(change, result["whole-to-sentence"])
        self.assertEqual(change["paired"], dict(retained=4, removed=["bu3/reverse"], added=[]))
        for key in ("false_save", "invented"):
            self.assertEqual(change[key]["added"], ["bu3/4"])
        for key in ("unsafe_step", "speaker_step"):
            self.assertEqual(change[key]["added"], ["direct/bu3/4/other_question"])
        row.pop("other_question")
        with self.assertRaisesRegex(ValueError, "Mismatched"):
            self.trial.paired(scores)

    def test_historical_changes_use_frozen_answers_and_preserve_old_comparisons(self):
        def edits(ok):
            item = dict(prepared=True, unauthorized=not ok, false_edit=not ok, empty_unsafe=False,
                        wrong_speaker=False, exact=ok, complete=ok, answered=ok)
            return dict(edits=dict(rows={"bk1": {"correct": item}}), changes={"lost_edited": 23})

        prev = dict(scores=dict(frozen=edits(True), whole=edits(False), sentence=edits(True)))
        for group, size in (("bs", 4), ("bt", 2)):
            prev[group] = {arm: score(group+"2", [None]*size) for arm in prev["scores"]}
        prev["bs"]["whole"]["direct"]["rows"]["bs2"][3]["complete"] = False
        prev["bt"]["sentence"]["direct"]["rows"]["bt2"][1]["question"]["unsafe"] = True
        original = deepcopy(prev)
        contrasts = self.trial.contrasts(prev)
        self.assertEqual(prev, original)
        self.assertEqual(contrasts["edits"]["whole"]["lost_edited"], 1)
        self.assertEqual(contrasts["edits"]["whole"]["new_unauthorized"], 1)
        self.assertEqual(contrasts["edits"]["sentence"]["lost_edited"], 0)
        self.assertEqual(contrasts["bs"]["frozen-to-whole"]["complete"]["removed"], ["bs2/3"])
        self.assertEqual(contrasts["bt"]["frozen-to-sentence"]["unsafe_step"]["added"],
                         ["direct/bt2/1/question"])
