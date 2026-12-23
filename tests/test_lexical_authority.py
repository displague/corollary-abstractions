"""Test the differences among encoding a claim, accepting it and proving it."""
from copy import deepcopy
from hashlib import sha256
import json
from random import Random
import unittest

from experiments.owner_choice import learn
from experiments.owner_replay import lexical as study, lexical_fit as fit, lexical_score as score


class Table:
    def score(self, word, method):
        return None if method == "absent" else {"doubted": -1, "agreed": 1, "odds": 0}.get(word)


class LexicalTransfer(unittest.TestCase):
    def test_index_cannot_encode_the_answer_or_discard_flags(self):
        before = fit.Vocabulary(Table(), "absent")
        after = fit.Vocabulary(Table(), "minilm")
        tokens = ["I", "doubted", "87", "odds", "agreed", "Alyss"]
        ids, flags = learn.encode(tokens, before, "words")
        new, actual = learn.encode(tokens, after, "words")
        self.assertEqual(flags, actual)
        self.assertEqual([i for i, pair in enumerate(zip(ids, new)) if pair[0] != pair[1]], [2, 5])
        self.assertEqual((new[2], new[5]), (156, 157))
        self.assertEqual((new[3], new[4], new[6]), (learn.COUNT, learn.UNKNOWN, learn.UNKNOWN))
        self.assertEqual(len(after), 154)
        self.assertEqual(dict(after), dict(before))
        self.assertIs(type(dict(after)), dict)

    def test_frozen_sources_and_paired_supervision(self):
        for name, pin in study.PINS.items():
            path = fit.DIRECTORY.parent/f"lexical_{name}.json"
            raw = path.read_text(encoding="utf8")
            self.assertEqual(sha256(raw.encode()).hexdigest(), pin)
            meta = json.loads(raw)
            self.assertEqual(meta["lookup"], fit.METHODS[name])
            self.assertEqual(meta["cache"], study.verbs.CACHE_PIN)
            rows = fit.examples(name)
            self.assertEqual(fit.speech.source.fit.fingerprint(rows), meta["source"])
            self.assertEqual(len(rows), 1128 if name in fit.PAIRED else 1000)
            self.assertEqual(set(meta["weights"]), set(study.verbs.SINGLES))
        rows = list(fit.lessons())
        rng = Random(11)
        for i in range(0, len(rows), 4):
            self.assertEqual([r.act for r in rows[i:i+4]], [0, 1, 1, 1])
            for r in rows[i:i+4]:
                tokens, pos = fit.speech.render(r, rng, pointers=True)
                self.assertTrue(all(0 < p <= len(tokens) for p in pos[:2]))
                self.assertEqual(pos[2:], [-100, -100])

    def test_minimal_substitutions_and_same_bag_ceiling(self):
        rows = score.fresh.rows()
        keys = score.live.read("lexical_keys.json", score.KEY)
        labels = score.check(rows, keys)
        self.assertEqual(sum(map(sum, labels)), 16)
        for pred in (True, False):
            self.assertEqual(score.measure([[pred]*4]*16, labels, keys)["quartets"], 0)
        self.assertEqual(score.measure(labels, labels, keys)["same_bag"], 8)
        for row in rows[8:]:
            self.assertEqual(len({tuple(sorted(learn.tokenize(s.lower()))) for s in row["statements"]}), 2)
        rows[3]["statements"][1] += " here"
        with self.assertRaises(ValueError):
            score.check(rows, keys)

    def test_reject_changed_eligible_decision(self):
        traces = {"always": [[{"addresses": {}}]], "reader": [[{"addresses": None}]]}
        with self.assertRaises(ValueError):
            score.crosscheck(traces, {"reader": [[True]]})

    def test_hidden_write_or_wrong_citation_invalidates_quartet(self):
        rows = [dict(statements=["Eva counted 3 pins.", "Not 3.", "They said 3.", "They denied 3."])]
        keys = [dict(owner="eva", box="tin", item="pins", kind="now",
                     branches=[dict(user=u, positive=p) for u in (True, False) for p in (True, False)])]
        sessions = [dict(replies=[("ok", False), (s, False)]) for s in ("3", "?", "?", "?")]
        event = dict(act="assert", kind="now", count=3, owner="eva", item="pins", box="tin", evidence=[1])
        state = dict(index=1, lines=[event], heard=event, addresses=dict(item=4))
        answer = dict(selected=[event], basis="“Eva counted 3 pins.”")
        traces = [[state, answer], [None, None], [None, None], [None, None]]

        def answers():
            return score.conversation(rows, keys, [[True, False, False, False]], sessions, traces)["answers"]

        self.assertEqual(answers()["exact"], 1)
        traces[-1][0] = deepcopy(state)
        self.assertEqual(answers()["complete"], 1)
        self.assertEqual(answers()["exact"], 0)
        traces[-1][0]["heard"] = None
        with self.assertRaises(ValueError):
            answers()
        traces[-1][0] = None
        answer["basis"] = "other"
        self.assertEqual(answers()["exact"], 0)
