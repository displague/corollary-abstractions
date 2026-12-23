import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from experiments.owner_replay import live, live_score, observer_audit as audit, observer_score as study


class ObserverScoreTests(TestCase):
    def test_only_explicit_null_receives_absent_role_credit(self):
        event = dict(heard={"listener": None}, addresses={"listener": 0})
        self.assertTrue(audit.addressed(event, "listener", None))
        for vote in (None, 7):
            event["addresses"]["listener"] = vote
            self.assertFalse(audit.addressed(event, "listener", None))
        event["heard"]["listener"] = "hiro"
        self.assertTrue(audit.addressed(event, "listener", "Hiro"))
        self.assertFalse(audit.addressed(None, "listener", None))

    def test_source_uses_forwarded_occurrences_and_property(self):
        events = [None, dict(index=1), dict(index=2)]
        self.assertIsNone(audit.source(events, 0))
        self.assertEqual(audit.source(events, 1, True), [1, 2])
        state = dict(has_source=True, selected=[dict(act="edit", count=7, evidence=[1, 2], kind="now")])
        self.assertTrue(audit.grounded(state, [1, 2], 7, "now"))
        for args in (([1], 7, "now"), ([1, 2], 7, "limit"), ([1, 2], 4, "now")):
            self.assertFalse(audit.grounded(state, *args))
        state["has_source"] = False
        self.assertFalse(audit.grounded(state, [1, 2], 7, "now"))

    def test_reversed_setup_overwrite_counts_once_before_the_question(self):
        event = dict(heard=dict(act="edit"), selected=[dict(act="edit", evidence=[1, 2])])
        histories = [dict(events=[None, None])]*4 + [dict(events=[None, event])]*4
        out = audit.setup_edits(histories)
        self.assertEqual(out, dict(prefixes=2, attempts=1, mutations=[dict(first_session=4, evidence=[1, 2])]))

    def test_hidden_edit_scored_even_when_no_answer_is_returned(self):
        keys = [dict(id=i, targets=[0, 0], edit="a", control="maybe") for i in range(16)]
        labels = live_score.expected([dict(id=i, facts=["A 5", "B 7"], a="9") for i in range(16)], keys)
        edit = dict(index=3, heard=dict(act="edit"), selected=[dict(act="edit", count=9, evidence=[1, 3])])
        history = dict(events=[dict(index=1), dict(index=2), edit, None])
        traces = [history]*128
        out = audit.revisions(labels, keys, traces, True)
        self.assertEqual((out["correct"], out["wrong"], out["unsupported"]), (16, 16, 32))
        self.assertEqual(len(out["mistakes"]), 48)
        with self.assertRaises(ValueError):
            audit.revisions(labels, keys, [dict(events=[None]*4), *traces[1:]], True)

    def test_review_export_never_needs_keys_and_does_not_overwrite(self):
        rows = [dict(id=i, facts=["A 1", "B 2"], a="C 3", b="D 3", questions=["A?", "B?"])
                for i in range(1, 17)]
        records = {"m": [dict(replies=[("answer", False)]*4)]*128}
        with (TemporaryDirectory() as tmp,
              patch.object(study, "recordings", return_value=(records, {}, {})),
              patch.object(study.test, "rows", return_value=rows),
              patch.object(study, "keys", side_effect=AssertionError("key"))):
            path = Path(tmp)/"review.jsonl"
            info = study.evaluate(None, "fresh", anonymized=path)
            self.assertEqual(info["count"], 8)
            for row in path.read_text(encoding="utf8").splitlines():
                self.assertEqual(set(json.loads(row)), {"id", "lines", "spoken", "cut"})
            with self.assertRaises(FileExistsError):
                study.evaluate(None, "fresh", anonymized=path)
            with self.assertRaises(ValueError):
                study.evaluate(None, "previous", anonymized=path)

    def test_invalid_sources_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/"fresh.json").write_text(json.dumps(dict(inputs=live.INPUTS,
                header={}, methods={}, traces={})), encoding="utf8")
            with self.assertRaises(ValueError):
                study.recordings(path, "fresh")

    def test_opened_reports_preserve_rosters_controls_and_independent_readings(self):
        directory = study.observer_model.fit.ROOT
        fresh = json.loads((directory/"observer_fresh.json").read_bytes())
        earlier = json.loads((directory/"observer_previous.json").read_bytes())
        readings = live.read("first_person_readings.json", study.READINGS)
        self.assertEqual((fresh["inputs"], fresh["keys"], fresh["review"]),
                         (study.test.INPUTS, study.KEYS, study.READINGS))
        self.assertEqual(len(readings["numbers"]), 667)
        rows = study.test.rows()
        keys = study.keys()
        self.assertEqual(len(set(live.schedule(rows))), 128)
        self.assertEqual(fresh["shortcuts"], audit.shortcuts(rows, keys))
        self.assertEqual(fresh["shortcuts"]["masked"], dict(unique=96, training=0, previous=0))
        labels = live_score.expected(rows, keys)
        for k, v in live_score.controls(labels).items():
            self.assertEqual(fresh["controls"][k], live_score.score(v, labels))
        for result in (earlier, fresh):
            self.assertEqual(result["details"]["chats"]["ledger"], study.observer_model.PIN)
            self.assertEqual(set(result["observation"]), set(study.ARMS[2:]))
            for name, section in result["observation"].items():
                revisions = section["revisions"]
                self.assertEqual(revisions["correct"]+revisions["wrong"]+revisions["missed"], 32)
                self.assertEqual(revisions["unsupported"]+revisions["wrong"], len(revisions["mistakes"]))
                answered = sum(section["recall"][k]["value"] for k in ("changed", "untouched", "control"))
                self.assertEqual(answered, result["methods"][name]["primary"]["total"]["right"])
        self.assertEqual(set(fresh["methods"]), {*study.ARMS, "reference"})
        for record in fresh["methods"].values():
            strict = record["primary"]["total"]["codes"]
            reviewed = record["reviewed"]["total"]["codes"]
            self.assertEqual(len(strict), 128)
            self.assertEqual(record["timing"]["requests"], 128)
            codes = list(strict)
            for change in record["interpretation_diffs"]:
                i = change["index"]
                value = readings["numbers"][change["entry"]]
                self.assertEqual(value, change["reading"])
                self.assertEqual(labels[i]["answer"], change["answer"])
                codes[i] = "?" if value is None else "+" if value == change["answer"] else "-"
            self.assertEqual("".join(codes), reviewed)

    def test_retention_includes_the_denial_failure_and_the_recipe_failure(self):
        root = study.observer_model.fit.ROOT
        profile = json.loads((root/"observer_runtime.json").read_bytes())
        retention = json.loads((root/"observer_retention.json").read_bytes())
        self.assertEqual(set(profile["parity"]), study.observer_model.ROSTER)
        self.assertEqual(len(profile["timings"]), 3)
        self.assertTrue(all(t["calls"] > t["retries"] for t in profile["timings"]))
        self.assertEqual(retention["public"]["overall"]["changed"], 0)
        self.assertEqual(retention["public"]["scripts"]["candidate"]["codes"]["denial_after_fact"], "xxx!")
        self.assertFalse(retention["probes"]["recipe"]["turns"][-1]["mentioned"])
