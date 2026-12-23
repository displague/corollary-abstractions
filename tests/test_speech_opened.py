"""The speech replay compares strict answers and distinct writes on already opened stories."""
import unittest
from unittest.mock import patch

from experiments.owner_replay import live, speech_opened as study, verbs, verbs_score


class OpenedSpeechTest(unittest.TestCase):
    def test_each_writer_uses_its_own_keys_and_frozen_item_report(self):
        for name, file, right, edits, inserts in (
                ("verbs", "items_verbs.json", 80, 8, 0),
                ("opening", "items_opening.json", 12, 2, 4),
                ("items", "items_fresh.json", 56, 2, 12)):
            with self.subTest(writer=name):
                cohort, stem, pin, _, _ = study.COHORTS[name]
                labels = verbs_score.expected(cohort.rows(), live.read(stem+"_keys.json", pin))
                saved = study.prior(name)
                audit = saved["audit"]["items"]
                bindings = saved.get("bindings", {}).get("items")
                receipt = study.check_prior(name, saved["methods"], audit, bindings)
                self.assertEqual(receipt["file"], file)
                self.assertEqual(len(labels), 128)
                self.assertEqual(saved["methods"]["items"]["primary"]["right"], right)
                self.assertEqual(audit["judgments"]["correct"], edits)
                self.assertEqual(audit["judgments"]["inserted"], inserts)

    def test_retiming_is_allowed_but_transcript_counts_and_history_are_frozen(self):
        saved = study.prior("items")
        methods = saved["methods"]
        audit, bindings = saved["audit"]["items"], saved["bindings"]["items"]
        methods["items"]["primary"]["ms_per_hit"] = 99
        self.assertTrue(study.check_prior("items", methods, audit, bindings)["matched"])
        for record, field in ((methods["plain"], "transcripts"), (methods["items"], "transcripts"),
                              (methods["items"]["primary"], "wrong"), (audit, "digest"),
                              (audit["judgments"], "correct"), (bindings["changes"], "rejected_insert")):
            with self.subTest(field=field), patch.dict(record, {field: None}), self.assertRaises(ValueError):
                study.check_prior("items", methods, audit, bindings)

    def test_eligibility_excludes_split_votes_and_judgment_addresses(self):
        def allowed(act, mine=0, theirs=0):
            return study.eligible(dict(frame=dict(act=act, mine=mine, theirs=theirs)))

        for act in ("now", "limit", "other"):
            self.assertTrue(allowed(act))
            self.assertFalse(allowed(act, mine=1))
            self.assertFalse(allowed(act, theirs=None))
        for act in (None, "review_now", "review_limit"):
            self.assertFalse(allowed(act))
        self.assertFalse(study.eligible({}))

    def test_attempts_and_insertions_do_not_multiply_with_repeated_questions(self):
        cohort, stem, pin, _, _ = study.COHORTS["items"]
        keys = live.read(stem+"_keys.json", pin)
        labels = verbs_score.expected(cohort.rows(), keys)
        # Simulate an unscored baseline and one rejected assertion with a correct final answer.
        arms = ("plain", "items", "test")
        methods = {k: [dict(replies=[("", False)]*4, ns=1000) for _ in labels] for k in arms}
        traces = {k: [[None]*4 for _ in labels] for k in arms[1:]}
        header = dict(ledger=verbs.PIN, lexicon=verbs.CACHE_PIN, variants={}, resets=dict.fromkeys(arms))
        run = dict(inputs=cohort.INPUTS, methods=methods, traces=traces, header=header)
        frame = dict(act="now", mine=0, theirs=0, owner=0, box=0)
        attempted = dict(frame=frame, addresses={"kind": None}, selected=[], heard=None, index=1)
        for turns in traces["test"][:8]:
            turns[0] = attempted
        i = next(j for j in range(0, 8, 2) if not labels[j]["user"])
        heard = dict(act="assert", kind=keys[0]["kind"], count=labels[i]["fresh"],
                     **keys[0]["facts"][labels[i]["target"]])
        for turns in traces["test"][i:i+2]:
            turns[2] = dict(attempted, index=3, heard=heard, lines=[heard])
        methods["test"][i]["replies"][-1] = (str(labels[i]["answer"]), False)
        with self.assertRaisesRegex(ValueError, "transcript"):
            study.grade("items", run)
        with patch.object(study, "check_prior", return_value={}):
            result = study.grade("items", run)
        self.assertEqual(result["changes"]["test"]["gained"], 1)
        self.assertEqual(result["methods"]["test"]["attempts"], 1)
        setup = result["audit"]["test"]["setup"]
        self.assertEqual((setup["lines"], setup["attempted"], setup["inserted"]), (32, 1, 0))
        review = result["audit"]["test"]["judgments"]
        self.assertEqual((review["total"], review["approved"], review["applied"]), (64, 32, 0))
        for field in ("attempted", "inserted", "rejected_attempt", "rejected_insert"):
            self.assertEqual(review[field], 1)
            self.assertEqual(result["bindings"]["test"]["changes"][field], 1)
