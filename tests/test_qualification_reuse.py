"""Synthetic qualification. No checkpoint, native library or local approval needed."""
import ctypes as c
import json
from math import tanh
from statistics import median
import sys
from unittest import TestCase
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, native
from experiments.owner_replay import observer_model as model, observer_vote as vote


class Vocabulary(dict):
    unknown = 5

    def get(self, key, default=None):
        return super().get(key, self.unknown)


LINES = ["", "word "*32, "else", "1", "else", "known"]


def synthetic(vocab, i):
    fit = learn.Reader(vocab, "words").eval().requires_grad_(False)
    for p in fit.parameters():
        p.zero_()
    fit.embedding.weight[0, 0] = i
    # The first forward unit fires only on a count. The second grows with
    # position, so all four pointer heads choose the null address.
    fit.embedding.weight[learn.COUNT, 0] = 1.
    fit.gru.weight_ih_l0[48, 0] = 1.
    fit.gru.bias_ih_l0[49] = 1.
    fit.pointer.weight[:, 1] = -1.
    fit.intent.bias[0] = .5*tanh(1.) + .00001
    if i == 2:
        fit.intent.weight[1, 0] = 1.
    return fit


def raw(weights, sentence):
    fit = c.cast(weights, c.POINTER(native.Weights)).contents
    words = c.cast(sentence, c.POINTER(native.Sentence)).contents
    result = native.Scores()
    result.intents[0] = .5*tanh(1.) + .00001
    if fit[0] == 2 and words[1] == learn.COUNT:
        result.intents[1] = .5*tanh(1.)
    for i, row in enumerate(result.pointers):
        row[:] = [-tanh(1.)*(1-2**(-i-1)) if words[i] else -1e4]*4
    return result


def fused(weights, sentence):
    # Retry all three for the third voter's near tie even though the other two agree.
    return vote.Votes(status=int(sentence[1] == learn.COUNT))


class QualificationTests(TestCase):
    def setUp(self):
        self.vocab = Vocabulary(known=4, **{f"w{i}": 5+i for i in range(153)})
        self.forwards = []
        with torch.random.fork_rng(devices=[]):
            self.fits = {f"words-{seed}": synthetic(self.vocab, i) for i, seed in enumerate(learn.SEEDS)}

        code = learn.Reader.forward.__code__

        def observe(frame, event, arg):
            if event == "call" and frame.f_code is code:
                self.forwards.append(int(frame.f_locals["ids"][0, 1]))

        self.addCleanup(sys.setprofile, sys.getprofile())
        sys.setprofile(observe)
        self.enterContext(patch.object(native, "BINARY"))
        self.approval = self.enterContext(patch.object(model, "approval"))
        self.probes = self.enterContext(patch.object(model.scope_native, "probes", return_value=LINES))
        library = self.enterContext(patch.object(c, "CDLL")).return_value
        self.single, self.panel = library.corollary_choice_v1, library.corollary_choice_vote_v1
        self.single.side_effect, self.panel.side_effect = raw, fused

    def qualify(self):
        return vote.qualify_fits(self.fits, ("words",))["words"]

    def test_only_the_repeated_torch_comparison_is_removed(self):
        earlier, control = vote.qualify_panels(model.qualify_files(self.fits), ("words",))["words"]
        self.assertEqual(len(self.forwards), 28)
        for _ in range(2):
            self.forwards.clear()
            for func in (self.single, self.panel, self.approval):
                func.reset_mock()
            individual, panel = self.qualify()
            self.assertEqual((self.single.call_count, self.panel.call_count, self.approval.call_count), (24, 4, 5))
            self.assertEqual(len(self.forwards), 12 + 1 + 3)  # single and whole-panel retries run live
            self.assertEqual(self.forwards.count(5), 6)
            self.assertEqual(panel.qualification, dict(calls=4, retries=1))
            self.assertEqual(panel.qualification, control.qualification)
            self.assertEqual(panel.reference.models, tuple(self.fits.values()))
            for a, b in zip(earlier.models, individual.models, strict=True):
                self.assertEqual(a.qualification, b.qualification)
                self.assertEqual((b.calls, b.fallbacks), (0, 0))
            self.assertEqual((panel.calls, panel.fallbacks), (0, 0))
            vote.compare(panel, LINES)
            self.assertEqual(len(self.forwards), 16 + 12 + 3)  # the queue never reaches inference

    def test_changed_weights_gradient_and_vocabulary_are_rejected(self):
        fit = self.fits["words-47"]
        original = fit.intent.bias.clone()
        for change in (lambda: fit.intent.bias.add_(.01), lambda: fit.requires_grad_(True),
                       lambda: self.vocab.update(unused=9), lambda: setattr(self.vocab, "unknown", 6)):
            def mutate(weights, sentence):
                change()
                return fused(weights, sentence)

            self.panel.side_effect = mutate
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "changed during"):
                self.qualify()
            fit.requires_grad_(False)
            fit.intent.bias.copy_(original)
            self.vocab.pop("unused", None)
            self.vocab.unknown = 5

    def test_native_copy_cannot_change_after_individual_checks(self):
        def mutate(weights, sentence):
            weights[1][-1] += .25
            return fused(weights, sentence)

        self.panel.side_effect = mutate
        with self.assertRaisesRegex(ValueError, "Native weights"):
            self.qualify()

    def test_hook_or_override_on_the_reader_or_any_child_is_rejected(self):
        fit = self.fits["words-47"]
        for layer in fit.modules():
            with self.subTest(layer=layer):
                with layer.register_forward_pre_hook(lambda *args: None), self.assertRaisesRegex(ValueError, "frozen"):
                    self.qualify()
                with patch.object(layer, "forward", layer.forward), self.assertRaisesRegex(ValueError, "frozen"):
                    self.qualify()
        with torch.nn.modules.module.register_module_forward_hook(lambda *args: None), self.assertRaises(ValueError):
            self.qualify()

        def instrument(weights, sentence):
            self.addCleanup(fit.intent.register_forward_hook(lambda *args: None).remove)
            return fused(weights, sentence)

        self.panel.side_effect = instrument
        with self.assertRaisesRegex(ValueError, "changed during"):
            self.qualify()

    def test_transient_vocabulary_change_on_only_the_native_call_is_rejected(self):
        # Return an incorrect ID only for the first native vote. The following
        # expected vote sees the original ID and all decisions still agree.
        original = self.vocab.get

        def lookup(key, default):
            if self.probes.call_count == 4 and not self.panel.call_count:
                return 6
            return original(key, default)

        self.vocab.get = lookup
        with self.assertRaisesRegex(ValueError, "Native panel input"):
            self.qualify()

    def test_same_ids_different_flags_or_different_probe_counts_are_rejected(self):
        for lines in (["Else", *LINES[3:]], LINES[:-1], [*LINES, "known"]):
            self.probes.side_effect = [LINES]*3 + [lines]
            with self.subTest(lines=lines), self.assertRaisesRegex(ValueError, "probe|input"):
                self.qualify()

    def test_raw_mask_nonwinning_score_and_decision_still_matter(self):
        def bad_mask(*args):
            result = raw(*args)
            result.pointers[-1][0] = 0.
            return result

        def bad_score(*args):
            result = raw(*args)
            result.intents[-1] += .01
            return result

        for func, error in ((bad_mask, "mask"), (bad_score, "drift")):
            self.single.side_effect = func
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.qualify()
        self.single.side_effect = raw
        wrong = vote.Votes()
        wrong.choices[3] = 1
        self.panel.side_effect = lambda *args: wrong
        with self.assertRaisesRegex(ValueError, "decision"):
            self.qualify()


class EvidenceTests(TestCase):
    def test_qualification_results_are_bound_to_the_opened_histories(self):
        root = model.fit.ROOT
        frozen = json.loads((root/"items_fresh.json").read_bytes())
        data = json.loads((root/"qualify_cost.json").read_bytes())
        checks = data["checks"]
        self.assertEqual(checks["inputs"], frozen["inputs"])
        self.assertEqual(checks["histories"], frozen["audit"]["items"]["digest"])
        self.assertEqual(checks["transcripts"], frozen["methods"]["items"]["transcripts"])
        self.assertEqual(checks["panels"], json.loads((root/"items_cost.json").read_bytes())[0]["panels"])
        self.assertEqual(checks["threads"], 1)
        self.assertEqual(set(checks["qualification"]), {"judgment", "items"})
        for group in checks["qualification"].values():
            self.assertEqual(group["panel"], dict(calls=34, retries=0))
            self.assertEqual(set(group["fits"]), set(map(str, learn.SEEDS)))
            for stats in group["fits"].values():
                self.assertEqual((stats["calls"], stats["skipped"], stats["retries"]), (34, 2, 0))
                self.assertLessEqual(max(stats["max_intent_error"], stats["max_pointer_error"]), native.TOLERANCE)
                self.assertFalse(any(v for k, v in stats.items() if k.endswith("_mismatches")))
        self.assertEqual([p["order"][0] for p in data["pairs"]], ["before", "after", "before"])
        for pair in data["pairs"]:
            for method in ("before", "after"):
                row = pair[method]
                self.assertEqual((row["timing"]["requests"], row["resets"]["requests"]), (128, 128))
                clock = row["process_ms"]
                self.assertLess(row["setup_ms"]["total"], clock["ready"])
                self.assertLess(clock["ready"], clock["first_session"])
                self.assertLess(clock["first_session"], clock["with_trace"])
        for method, count in (("before", 0), ("after", 204)):
            calls = data["profiles"][method]["calls"]
            self.assertEqual((calls["fit_torch"], calls["fit_logits"], calls["panel_vote"]), (204, 408, 72))
            self.assertEqual(calls.get("panel_torch", 0), 204-count)
            self.assertEqual(calls.get("panel_reuse", 0), count)
            self.assertEqual(calls.get("fit_save", 0), count)
        for stage, field, target in (("total", "setup", .10), ("qualification", "qualification", .25)):
            old, new = (median(p[k]["setup_ms"][stage] for p in data["pairs"]) for k in ("before", "after"))
            self.assertAlmostEqual(data["median_reduction"][stage], 1-new/old, places=5)
            self.assertEqual(data["predictions"][field], 1-new/old >= target)
        profile = data["profiles"]["before"]
        share = profile["ms"]["panel_torch"]/profile["total_ms"]
        self.assertAlmostEqual(data["repeated_torch_fraction"], share, places=5)
        self.assertEqual(data["predictions"]["repeated"], share >= .30)
