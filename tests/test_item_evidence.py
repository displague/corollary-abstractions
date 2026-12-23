"""Exercise the item-specific evidence and crossed interventions without opening test data."""
from copy import deepcopy
import unittest

from experiments.owner_replay import items_audit as audit, items_diagnosis, items_score


class ItemEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(facts=["Ada tin 3 pins", "Ada tin 8 clips"],
                        branches=["Ada tin 5 pins"]*4, questions=["Ada tin pins?", "Ada tin clips?"])
        self.key = dict(kind="now", target=0, facts=[dict(owner="ada", box="tin", item=item)
                                                    for item in ("pins", "clips")])

    def test_contrast_needs_an_unambiguous_reference(self):
        self.assertEqual(audit.contrast(self.row, self.key), "item")
        with self.assertRaises(ValueError):
            audit.contrast(dict(self.row, questions=["Ada tin?", "Ada tin clips?"]), self.key)
        slices = items_score.slices([self.row], [self.key], {})
        self.assertEqual(set(slices["deviations"]), {"target", "stories", "kind"})

    def test_answer_and_citation_are_independent(self):
        fact = dict(self.key["facts"][0], kind="now", act="assert", evidence=[1], count=3)
        edit = dict(fact, count=5, act="edit", evidence=[1, 3])
        quote = "“Ada tin 3 pins” “Ada tin 5 pins”"
        events = [dict(index=1, heard=fact, lines=[fact]), None,
                  dict(index=3, selected=[edit], basis=quote, lines=[edit]),
                  dict(index=4, selected=[edit], has_source=True, basis=quote)]
        label = dict(answer=5, slot=0, target=0, changed=True, user=True, fresh=5)

        def score(history):
            return audit.trace([self.row], [self.key], [label], [history], [dict(replies=[("5", False)])])

        good = score(events)
        self.assertEqual(good["answers"]["right_exact"], 1)
        self.assertEqual(good["changes"]["exact"], 1)
        for bad in (dict(basis="“Ada tin 5 pins”"), dict(selected=[dict(edit, item="clips")]),
                    dict(selected=[dict(edit, evidence=[2, 3])])):
            history = deepcopy(events)
            history[-1].update(bad)
            self.assertEqual(score(history)["answers"]["right_exact"], 0)
            self.assertEqual(score(history)["answers"]["right"], 1)
        label["user"] = False
        self.assertEqual(score(events)["changes"]["unsupported"], 1)

    def test_dropped_histories_use_the_target_index(self):
        script = [("ok", False), ("ok", False)]
        events = [None, dict(addresses=dict(item=4)), None]
        runs = []
        labels = []
        for i in range(2):
            runs.extend([{}, {"items": (script + [("3" if not i else "unsure", False)], events)}])
            labels.append(dict(slot=i, target=1, prior=3, user=False))
        counts = audit.missing(runs, labels, "items")
        self.assertEqual(counts["rejected_attempt"], 1)
        self.assertEqual(counts["inserted"], 0)
        self.assertEqual(counts["other_right"], 1)
        self.assertEqual(counts["target_spoken"], 0)
        with self.assertRaises(ValueError):
            audit.missing(runs[:-1], labels, "items")

    def test_interaction_contribution_is_shared(self):
        values = [3 + 4*int(mask & 5 == 5) - 2*int(bool(mask & 8)) for mask in range(16)]
        self.assertEqual(items_diagnosis.attribution(values),
                         dict(opening=2, nouns=0, review=2, question=-2))
