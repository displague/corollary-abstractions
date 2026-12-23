"""Check the admission intervention and provenance audit without loading models."""
from collections import Counter
from dataclasses import replace
import json
import unittest

from experiments.owner_replay import missing_loss as study, verbs


class MissingLoss(unittest.TestCase):
    def test_change_only_eligible_permissions(self):
        fact = verbs.Frame("limit", 2, 5, 0, 0)
        denied = replace(fact, act="other")
        protected = [replace(fact, act="review_now", mine=1, theirs=6),
                     replace(fact, act="review_limit"), replace(fact, act=None),
                     replace(fact, mine=1), replace(fact, theirs=None)]
        for mode in study.MODES:
            for turn in (1, 2, 3):
                for frame in protected:
                    self.assertIs(study.intervene(frame, mode, turn, 3), frame)
        self.assertEqual(study.intervene(fact, "veto", 2, 2), denied)
        self.assertIs(study.intervene(fact, "veto", 2, 3), fact)
        self.assertEqual(study.intervene(fact, "first", 2, 3), denied)
        self.assertIs(study.intervene(denied, "first", 1, 3), denied)
        self.assertEqual(study.intervene(denied, "bit", 2, 3), replace(fact, act="now"))
        self.assertEqual(study.intervene(fact, "bit", 3, 3), denied)
        self.assertEqual(study.intervene(fact, "none", 1, 3), denied)
        with self.assertRaises(ValueError):
            study.intervene(fact, "invalid", 1, 3)

    def test_count_once_even_when_hidden_on_the_second_question(self):
        event = dict(act="assert", count=80)
        step = dict(addresses={}, heard=event, lines=[event], selected=[])
        label = dict(target=1, fresh=80)

        def trace(text, chosen):
            replies = [("46", False), ("80", False), (text, False)]
            return replies, [{}, step, dict(selected=chosen)]

        pair = [trace("46", []), trace("", [])]
        counts = Counter()
        study.writes(pair, label, counts)
        self.assertEqual(counts["branches"], 1)
        self.assertEqual(counts["inserts"], counts["insert_acknowledged"])
        self.assertEqual((counts["insert_spoken"], counts["insert_hidden"]), (0, 1))
        pair[1] = trace("80", [event])
        study.writes(pair, label, counts)
        self.assertEqual((counts["insert_spoken"], counts["insert_hidden"]), (1, 1))
        pair[1] = trace("80", [])
        study.writes(pair, label, counts)
        self.assertEqual(counts["insert_other_answer"], 1)
        pair[0][1][1] = dict(step, lines=[])
        with self.assertRaisesRegex(ValueError, "Different histories"):
            study.writes(pair, label, counts)

    def test_right_amount_requires_both_sources_and_binding(self):
        story = study.items_reference.rows()[5]
        key = study.live.read("items_keys.json", study.items_score.KEYS)[5]
        labels = study.verbs_score.expected([story], [key])
        branch = story["branches"][0]
        row = dict(act="edit", count=80, kind=key["kind"], evidence=[2, 3], **key["facts"][1])
        state = dict(has_source=True, selected=[row], basis=f"“{story['facts'][1]}” “{branch}”")

        def matches(answer, dropped=False):
            run = ([("80", False)], [dict(index=1), dict(index=2), dict(index=3), answer])
            return study.sourced(run, story, key, labels[1], branch, dropped)

        self.assertTrue(matches(state))
        self.assertFalse(matches(state, True))
        self.assertFalse(matches(dict(state, basis=f"“{branch}”")))
        for change in (dict(evidence=[3]), dict(evidence=[3, 2]), dict(item="washers"), dict(kind="limit")):
            self.assertFalse(matches(dict(state, selected=[dict(row, **change)])))

    def test_replay_agrees_with_the_frozen_writers(self):
        data = json.loads((study.RESULTS/"missing_loss.json").read_bytes())
        prior = json.loads((study.RESULTS/"judges_items.json").read_bytes())
        self.assertEqual(data["inputs"], prior["inputs"])
        self.assertEqual(data["keys"], prior["keys"])
        self.assertEqual(set(data["methods"]), set(study.ARMS))
        expected = {
            "pointed": json.loads((study.RESULTS/"judges_retention.json").read_bytes())["dropped"]["digest"],
            "grounded": json.loads((study.RESULTS/"lexical_retention.json").read_bytes())["dropped"]["digest"],
            "items": json.loads((study.RESULTS/"items_fresh.json").read_bytes())["dropped"]["items"]["digest"],
        }
        self.assertEqual(data["checked_dropped"], expected)
        for arm, digest in expected.items():
            self.assertEqual(data["methods"][arm]["dropped"]["natural"]["digest"], digest, arm)
        for arm, report in data["methods"].items():
            actual = report["intact"]["natural"]
            old = prior["bindings"][arm]
            self.assertEqual(actual["retained"], old["answers"]["right_exact"])
            self.assertEqual(actual["rejected"]["inserts"], old["changes"]["rejected_insert"])
            dropped = report["dropped"]
            self.assertEqual(dropped["first"], dropped["veto"])
            self.assertEqual(dropped["veto"]["lost"], 0)
            self.assertGreater(report["intact"]["first"]["lost"], 0)
            for group in ("approved", "rejected"):
                count = dropped["natural"][group]
                self.assertEqual(count["branches"], 32)
                self.assertEqual(count["inserts"], count["insert_spoken"] + count["insert_hidden"])
                for mode in ("veto", "bit", "none"):
                    for field in ("inserts", "edits", "target_spoken"):
                        self.assertEqual(dropped[mode][group][field], 0)
        pointed = data["methods"]["pointed"]
        rejected = pointed["dropped"]["natural"]["rejected"]
        self.assertEqual((rejected["insert_spoken"], rejected["insert_hidden"]), (2, 4))
        cases = [x for x in pointed["routes"]["dropped_insertions"] if not x["approved"]]
        self.assertEqual(len(cases), 6)
        self.assertTrue(all(x["vote"] == "open" for x in cases))
        self.assertEqual([(x["prior"], x["intact_source"]) for x in cases if x["duplicate"]],
                         [(65, "exact"), (65, "exact")])
