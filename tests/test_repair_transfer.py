"""Offline repair contrasts with synthetic features and no installed checkpoints."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

from experiments.owner_replay import repair_chat as chat, repair_fit as fit, repair_trial as trial


class Transfer(unittest.TestCase):
    def test_pinned_training_and_disjoint_masked_continuations(self):
        samples = list(fit.samples())
        self.assertEqual((len(samples), sum(label for _, label in samples)), (200, 58))
        extra = [s for group in fit.c.OPENED for pair in fit.c.pairs(group) for s in pair]
        self.assertEqual(len(extra), 96)
        seen = {tuple(fit.mask(s)[0]) for s, _ in samples}
        seen.update(tuple(fit.mask(s)[0]) for s in extra)
        for cohort in (trial, chat):
            rows = trial.read("blind", cohort.INPUTS)
            keys = trial.read("keys", cohort.KEYS)
            turns = {tuple(fit.mask(row[side])[0]) for row in rows for side in ("a", "b")}
            self.assertEqual(len(turns), 64)
            self.assertFalse(seen & turns)
            seen.update(turns)
            self.assertEqual([k["id"] for k in keys], list(range(1, 33)))
            self.assertEqual(sum(k["kind"] == "limit" for k in keys), 16)
            self.assertEqual(sum(0 in (k["a"], k["b"]) for k in keys[16:]), 8)
        with patch.object(Path, "read_text", return_value="[]"):
            with self.assertRaisesRegex(ValueError, "Changed source"):
                list(fit.samples())
            for cohort in (trial, chat):
                with self.assertRaisesRegex(ValueError, "Changed repairs"):
                    trial.read("blind", cohort.INPUTS)

    def test_class_balanced_ridge_centers_on_the_two_classes(self):
        # Four units of total weight, two on each distinct feature vector.
        x = torch.tensor([[2., 0.]] + [[1., 1.]] * 3, dtype=torch.float64)
        y = x.new_tensor([1., -1., -1., -1.])
        w, b = fit.coefficients(x, y)
        expected = x.new_tensor([2., -2.]) / 2.1
        torch.testing.assert_close(w, expected)
        torch.testing.assert_close(b, -expected[0])
        with self.assertRaises(ValueError):
            fit.coefficients(x, y.abs())

    def test_word_and_pooled_fit_use_masked_inputs_at_both_ends(self):
        self.assertEqual(fit.mask("It’s 7 or 91."), fit.mask("it's 23 or 8."))
        self.assertEqual(fit.mask("Change 4 to 12."),
                         (["change", "[MASK]", "to", "[MASK]", "."], [1, 3]))
        samples = [("Change 4 to 12.", True), ("Keep 12 and 4.", False)]
        observed = []

        class Encoder:
            info = {"model": "synthetic"}

            def __call__(self, items):
                observed.extend(items)
                vectors = torch.zeros(len(items), 1, 384)
                for i, (tokens, _) in enumerate(items):
                    vectors[i, 0, 0] = 1 if tokens[0] == "change" else -1
                return vectors

        with (TemporaryDirectory() as tmp,
              patch.object(fit, "samples", return_value=samples),
              patch.object(fit.c.role_vectors, "Encoder", Encoder)):
            folder = Path(tmp) / "synthetic"
            weights = fit.fit(folder)["weights"]
            vocab = torch.load(folder / "words.pt", weights_only=True)["vocab"]
            self.assertIn("change [MASK]", vocab)
            self.assertFalse(any(ch.isdigit() for term in vocab for ch in term))
            for mode in ("words", "pooled"):
                raw = (folder / (mode + ".pt")).read_bytes()
                predict = fit.load(mode, raw, weights[mode], Encoder())
                self.assertIs(predict("Change 18 to 7."), True)
                self.assertIs(predict("Keep 7 and 18."), False)
            self.assertEqual(observed, [fit.mask(s) for s, _ in samples] * 2)


class RepairScoring(unittest.TestCase):
    def test_pointer_counts_distinct_words_and_breaks_ties_by_recency(self):
        facts = ("Jo has 10 blue pens.", "Ali has 15 red pens.")
        self.assertEqual(trial.pointer(facts, "Jo has 15 pens."), 0)
        self.assertEqual(trial.pointer(facts[::-1], "Jo has 15 pens."), 1)
        self.assertEqual(trial.pointer(facts, "Jo Jo Jo and Ali have 20 pens."), 1)
        self.assertEqual(trial.pointer(facts, "Make that 10 pens."), 1)

    def test_complete_story_requires_both_owners_in_both_versions(self):
        row = dict(id=1, facts=["Jo has 1.", "Ali has 3."], a="Jo has 5.", b="Imagine 5.")
        key = dict(id=1, kind="now", a=0, b=None)
        answers = dict(a=[(5, "now"), (3, "now")], b=[(1, "now"), (3, "now")])

        def score():
            return trial.score([row], [key], [answers])

        self.assertEqual(score()["property_stories"], 1)
        answers["b"][1] = (3, "limit")
        result = score()
        self.assertEqual((result["both"], result["stories"], result["property_stories"]), (2, 1, 0))
        answers["a"] = [(1, "now"), (5, "now")]
        answers["b"] = [(True, "now"), (5, "now")]
        self.assertEqual(score(), dict(total=4, right=0, wrong=3, unscored=1, edits_right=0,
                                       stale=1, changed_other=1, false_updates=1,
                                       both=0, stories=0, property_stories=0))
        for bad in (dict(row, b="Imagine 6."), dict(row, facts=["Jo has 5.", "Ali has 3."])):
            with self.assertRaises(ValueError):
                trial.score([bad], [key], [answers])
        for bad in (dict(key, a=True), dict(key, b=1), dict(key, id=2)):
            with self.assertRaises(ValueError):
                trial.score([row], [bad], [answers])
        answers["a"].pop()
        with self.assertRaises(ValueError):
            score()

    def test_each_question_gets_a_fresh_prefix_before_any_key_is_opened(self):
        rows = trial.read("blind", chat.INPUTS)
        calls = []

        def ask(lines, question):
            calls.append((lines.copy(), question))
            lines.clear()
            return None, None

        read = trial.read

        def labels(name, pin):
            self.assertEqual(len(calls), 128)
            return read(name, pin)

        with patch.object(trial, "read", labels):
            result = trial.measure(rows, ask=ask, keys=chat.KEYS)
        self.assertEqual(calls, [([*r["facts"], r[side]], q) for r in rows
                                 for side in ("a", "b") for q in r["questions"]])
        self.assertEqual(result["total"]["unscored"], 128)

    def test_punctuation_shortcut_and_last_slot_controls(self):
        for cohort in (trial, chat):
            rows = trial.read("blind", cohort.INPUTS)
            keep = trial.measure(rows, decide=lambda *_: None, keys=cohort.KEYS)
            self.assertEqual(keep["timing"]["requests"], 64)
            self.assertEqual((keep["total"]["right"], keep["total"]["stories"]), (96, 0))
            with patch.object(chat, "augmented", return_value=lambda _: True):
                state = chat.state(rows, cohort.KEYS)
            self.assertEqual((state["training"], state["overlap"]), (296, 0))
            self.assertEqual((state["single_edits"], state["single_others"]), (25, 5))
            methods = state["methods"]
            last = methods["augmented-last"]
            self.assertEqual((last["implicit"]["changed_other"], last["named"]["changed_other"]), (0, 8))
            self.assertEqual((last["total"]["edits_right"], last["total"]["false_updates"]), (24, 32))
            if cohort is trial:
                self.assertEqual(methods["punctuation-links"]["total"]["stories"], 24)
            else:
                self.assertEqual(methods["augmented-links"]["total"]["edits_right"], 32)
                for method in ("punctuation-links", "punctuation-last"):
                    self.assertEqual(methods[method]["decisions"], keep["decisions"])
