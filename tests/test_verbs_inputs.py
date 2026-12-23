"""Made-up review messages only. No studies, models, external files or saved outputs."""

import json
from unittest import TestCase

from experiments.owner_replay import verbs_inputs as inputs


class Lookup:
    rows = {"favor": (1, -1, 0, 0), "avoid": (-1, 1, 0, 0)}

    def score(self, word, method):
        if word not in self.rows:
            return None
        if method == "shuffled":
            return -self.rows[word][0]
        return self.rows[word][inputs.verbs.COLUMNS.index(method)]


def example(yes="favor", no="avoid"):
    row = dict(id=7, facts=["Pax has 2 pins.", "Ziv has 5 pins."], branches=[],
               questions=["Pax pins?", "Ziv pins?"])
    key = dict(id=7, target=0, kind="now", branches=[],
               facts=[dict(owner="pax", box="pins"), dict(owner="ziv", box="pins")])
    for user, other in ((False, True), (True, False), (True, True), (False, False)):
        row["branches"].append(f"I {yes if user else no} and Jo {yes if other else no} 8.")
        key["branches"].append(dict(mine=2, theirs=5, user=user, other=other))
    return row, key


def audit(row, key, vocab=None):
    return inputs.audit([row], [key], vocab or {}, Lookup())


class InputTests(TestCase):
    def test_matched_pairs_count_each_review_once_and_preserve_ties(self):
        result = audit(*example())
        self.assertEqual(result, json.loads(json.dumps(result)))
        self.assertEqual((result["stories"], result["branches"]), (1, 4))
        self.assertEqual(result["pairs"], dict(total=2, collapsed=2, same_ids=2,
                         same_after_user=2, same_from_other=2, shared_tail_tokens={"5": 2}))
        self.assertEqual(result["joint"], dict(retained=0, dictionary=4, distinct=2))
        for role in ("mine", "theirs"):
            self.assertEqual(result["slots"][role], dict(retained=0, dictionary=4, distinct=2,
                                                         training_hits=0, training_forms=[]))
        for name in ("numbers", "numerals", "tokens", "words", "characters", "punctuation"):
            self.assertEqual(result["shortcuts"][name], dict(larger=0, smaller=0, ties=2))
        for group in result["crossed"].values():
            self.assertEqual(group, dict(total=1, user_last=0))
        for control in result["blind"].values():
            self.assertEqual(control, dict(hits=2, wrong=2, ties=0, misses=0))

    def test_shape_and_vocabulary_can_prevent_a_collapse_independently(self):
        shape = audit(*example("favors", "avoid"))
        self.assertEqual((shape["pairs"]["same_ids"], shape["pairs"]["collapsed"]), (2, 0))
        self.assertEqual(shape["shortcuts"]["characters"]["larger"], 2)
        self.assertEqual(shape["slots"]["mine"]["dictionary"], 2)
        self.assertEqual(shape["joint"]["dictionary"], 1)
        self.assertEqual(shape["positions"]["minilm"]["mine"], dict(hits=2, wrong=0, ties=0, misses=2))
        known = audit(*example(), vocab={"favor": 4})
        self.assertEqual(known["pairs"]["same_ids"], 0)
        self.assertEqual(known["slots"]["mine"]["retained"], 2)
        self.assertEqual(known["slots"]["theirs"]["retained"], 2)
        self.assertEqual(known["joint"]["retained"], 1)

    def test_subject_only_swap_changes_last_control_and_keeps_verb_polarity(self):
        row, key = example()
        row["branches"][0] = "Jo favor and I avoid 8."
        key["branches"][0].update(mine=5, theirs=2)
        result = audit(row, key)
        self.assertEqual(result["swaps"], dict(total=1, reversed_roles=1, fixed_verbs=1, exact=1))
        self.assertEqual(result["blind"]["last"]["hits"], 3)
        self.assertEqual(result["blind"]["other"]["hits"], 2)
        self.assertEqual(result["crossed"]["user_0_other_1"]["user_last"], 1)
        scores = result["positions"]
        self.assertEqual(scores["minilm"]["last"]["hits"], 3)
        for role in ("mine", "theirs"):
            self.assertEqual(scores["minilm"][role]["hits"], 4)
            self.assertEqual(scores["trigrams"][role]["wrong"], 4)
            self.assertEqual(scores["shuffled"][role]["wrong"], 4)
            self.assertEqual(scores["identity"][role]["ties"], 4)
            self.assertEqual(scores["domains"][role]["ties"], 4)
        row["branches"][0] = "Jo favor but I avoid 8."
        self.assertEqual(audit(row, key)["swaps"]["exact"], 0)

    def test_training_inflections_are_detected_without_stemming_unrelated_words(self):
        for pair in (("verifies", "denying"), ("proven", "disproven"),
                     ("establishes", "challenging"), ("accept", "contests")):
            result = audit(*example(*pair))
            for role in ("mine", "theirs"):
                self.assertEqual(result["slots"][role]["training_hits"], 4)
                self.assertEqual(result["slots"][role]["training_forms"], sorted(pair))
        self.assertEqual(audit(*example("proof", "contradiction"))["slots"]["mine"]["training_hits"], 0)

    def test_lengths_use_the_sign_not_the_branch_order(self):
        row, key = example()
        row["branches"][2] = "I favor and Jo favor 10, again!"
        result = audit(row, key)
        for name in ("numerals", "tokens", "words", "characters", "punctuation"):
            self.assertEqual(result["shortcuts"][name], dict(larger=1, smaller=0, ties=1))
        row["branches"].reverse()
        key["branches"].reverse()
        self.assertEqual(result, audit(row, key))

    def test_misaligned_stories_crosses_and_bad_addresses_fail_closed(self):
        row, key = example()
        with self.assertRaises(ValueError):
            audit(row, dict(key, id=8))
        with self.assertRaises(ValueError):
            inputs.audit([row, row], [key, key], {}, Lookup())
        with self.assertRaises(ValueError):
            audit(row, dict(key, branches=key["branches"][:-1]))
        for change in (dict(user=True), dict(user=0), dict(mine=True), dict(mine=0),
                       dict(mine=5), dict(theirs=6), dict(theirs=9)):
            row, key = example()
            key["branches"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit(row, key)
