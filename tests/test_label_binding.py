"""ADR 0069 specialist controls with synthetic tensors and scripted panels."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import Instances, NoteReading, Reading, ReportReading, request


TEXT = "Pia's glin holds 8 beads for mip."
TURN = request(TEXT)
AT = (3, 6, 5, 0, -1)
ASSERTION = Reading("assert", "individual", "direct", *AT)
REPORT = "Ted says Pia's glin holds 8 beads."
SAID = (5, 8, 7, 2, 0)


def scores(kind, *, confidence=.90, weak=None):
    import torch
    from label_binding import KINDS, ROLES
    intent = torch.full((len(KINDS),), -300.)
    i = KINDS.index(kind)
    intent[[i, (i+1) % len(KINDS)]] = torch.tensor([confidence, 1-confidence]).log()
    links = torch.full((LIMIT, len(ROLES)), -300.)
    for j, pos in enumerate(SAID if kind == "report" else AT):
        if pos >= 0:
            p = .599 if j == weak else .60
            links[[pos, pos+1], j] = torch.tensor([p, 1-p]).log()
    return intent, links


@unittest.skipUnless(find_spec("torch"), "optional label binding readers")
class LabelBindingTests(unittest.TestCase):
    def setUp(self):
        import label_binding
        self.b = label_binding
        self.prior = Mock()
        self.prior.classify.return_value = None
        self.prior.target.classify.return_value = "capacity"
        self.direct = self.b.Binding("direct", AT)

    def panel(self, *votes):
        return self.b.Compose(self.prior, [Mock(classify=Mock(return_value=v)) for v in votes])

    def test_fields_preserve_anonymous_equality_case_and_suffix_but_mask_values(self):
        vocab, english = {"holds": 3, "8": 4}, {"mip": 4, "8": 5}
        t = request("Mip holds 8 beads for mip.")
        rows = self.b.fields(t, vocab, english)
        self.assertEqual(rows[0], (1, 4, 0, 1, 1, 0))
        self.assertEqual(rows[1], (3, 0, 0, 0, 0, 1))
        self.assertEqual(rows[2], (2, 0, 0, 0, 0, 0))
        self.assertEqual(rows[5], (1, 4, 1, 0, 0, 0))
        self.assertEqual(rows[7:], ((0,)*6,)*(LIMIT-7))
        self.assertEqual(rows, self.b.fields(request("Mip holds 62 beads for mip."), vocab, english))
        with self.assertRaises(ValueError):
            self.b.fields(replace(t, tokens=("mip",)*(LIMIT+1)), vocab, english)

    def test_decode_requires_confident_intent_and_every_required_role(self):
        self.assertIsNone(self.b.decode(*scores("skip")))
        for kind in ("direct", "deny", "uncertain", "assume", "report"):
            expected = self.b.Binding(kind, SAID if kind == "report" else AT)
            self.assertEqual(self.b.decode(*scores(kind)), expected)
            self.assertIsNone(self.b.decode(*scores(kind, confidence=.899)))
            for j in range(5 if kind == "report" else 4):
                self.assertIsNone(self.b.decode(*scores(kind, weak=j)), (kind, j))

    def test_bad_score_shapes_and_nonfinite_scores_abstain(self):
        a, p = scores("direct")
        for intent, links in ((None, p), (a, None), (a.long(), p), (a, p.long()),
                              (a[None], p), (a[:-1], p), (a, p[:-1]), (a, p[:, :-1]),
                              (a*float("nan"), p), (a, p*float("inf"))):
            self.assertIsNone(self.b.decode(intent, links))

    def test_classify_requires_a_single_example_from_both_heads(self):
        import torch
        base = self.b.labels.Reader({"holds": 3}, "both", {"mip": 4}, torch.ones(5, 24))
        model = self.b.Reader(base, "tuned")
        a, p = (v[None] for v in scores("direct"))
        with patch.object(model, "forward", return_value=(a, p)) as forward:
            self.assertEqual(model.classify(TURN), self.direct)
            expected = torch.tensor([self.b.fields(TURN, base.vocab, base.english)])
            torch.testing.assert_close(forward.call_args.args[0], expected)
            for malformed in ((None, p), (a, None), (a[:0], p), (a, p[:0]),
                              (a.repeat(2, 1), p), (a, p.repeat(2, 1, 1)), (a.long(), p)):
                forward.return_value = malformed
                self.assertIsNone(model.classify(TURN))

    def test_same_new_heads_but_independent_encoders_and_masked_pointers(self):
        import torch
        base = self.b.labels.Reader({"holds": 3}, "both", {"mip": 4}, torch.ones(5, 24))
        with torch.no_grad():
            base.words.weight[1:].fill_(.125)
        with (torch.random.fork_rng(devices=[]),
              patch.object(torch, "manual_seed", side_effect=torch.random.default_generator.manual_seed),
              patch.object(self.b.labels, "load", side_effect=[deepcopy(base) for _ in self.b.ARMS]),
              patch.object(Path, "read_bytes", return_value=b"synthetic")):
            nets = {arm: self.b.build(Path("synthetic"), arm, 11)[0] for arm in self.b.ARMS}
        x = torch.tensor([self.b.fields(t, base.vocab, base.english) for t in (TURN, request(REPORT))])
        for arm, net in nets.items():
            self.assertNotIn("external", net.state_dict())
            self.assertNotEqual(net.external.data_ptr(), base.external.data_ptr())
            for component in (net.words, net.encoder):
                self.assertTrue(all(p.requires_grad == (arm != "frozen") for p in component.parameters()))
            self.assertEqual(torch.equal(net.words.weight, base.words.weight), arm != "scratch")
            self.assertNotEqual(net.words.weight.data_ptr(), base.words.weight.data_ptr())
            for component in ("read", "intent", "pointer"):
                for a, b in zip(getattr(net, component).parameters(),
                                getattr(nets["frozen"], component).parameters(), strict=True):
                    self.assertTrue(a.requires_grad and torch.equal(a, b))
            with torch.inference_mode():
                a, p = net(x)
                self.assertEqual(a.shape, (2, 6))
                self.assertEqual(p.shape, (2, LIMIT, 5))
                self.assertTrue(torch.isfinite(a).all() and torch.isfinite(p).all())
                self.assertFalse(p.softmax(1)[x[:, :, 0].eq(0)].any())

    def test_prior_readings_questions_and_multiple_quantities_bypass_both_panels(self):
        panel = self.panel(self.direct, self.direct, self.direct)
        for prior in (ASSERTION, replace(ASSERTION, act="correct"), NoteReading("contents", "individual", "direct", *AT)):
            self.prior.classify.return_value = prior
            self.assertIs(panel.classify(TURN), prior)
        for prior in (None, "other"):
            self.prior.classify.return_value = prior
            for text in ("How many beads can Pia's glin hold?", "Pia's glin holds 8 beads and 6 pins."):
                self.assertIs(panel.classify(request(text)), prior)
        for net in panel.models:
            net.classify.assert_not_called()
        self.prior.target.classify.assert_not_called()

    def test_require_three_typed_votes_and_a_majority_on_the_whole_proposal(self):
        v = self.direct
        split = [self.b.Binding("direct", at) for at in ((8, 6, 5, 0, -1), (3, 4, 5, 0, -1), (3, 6, 5, 8, -1))]
        self.prior.classify.return_value = "other"
        for votes in ([], [v, v], [v]*4, [v, None, None], [v, replace(v, kind="deny"), None], split):
            self.assertEqual(self.panel(*votes).classify(TURN), "other")
        # False and 0 would otherwise compare equal when counting whole proposals.
        for bad in (False, [], "direct", replace(v, kind="correct"), replace(v, kind="skip"),
                    replace(v, positions=list(AT)), replace(v, positions=AT[:-1]),
                    replace(v, positions=(3, 6, 5, False, -1))):
            self.assertEqual(self.panel(v, bad, v).classify(TURN), "other")
        self.prior.target.classify.assert_not_called()

    def test_direct_requires_prior_target_permission_even_after_a_majority(self):
        panel = self.panel(self.direct, None, self.direct)
        for prior in (None, "other"):
            self.prior.classify.return_value = prior
            for label in ("capacity", "contents", None, "deny", "uncertain", "assume", "report", "assert", []):
                target = self.prior.target.classify
                target.reset_mock()
                target.return_value = label
                vote = panel.classify(TURN)
                target.assert_called_once_with(TURN)
                if label == "capacity":
                    self.assertEqual(vote, ASSERTION)
                elif label == "contents":
                    self.assertEqual(vote, NoteReading("contents", "individual", "direct", *AT))
                else:
                    self.assertIs(vote, prior)

    def test_nonassertions_and_speaker_reports_never_gain_write_permission(self):
        for kind, text, expected in (
                ("assume", TEXT, NoteReading("assume", "individual", "direct", *AT)),
                ("deny", TEXT, replace(ASSERTION, act="deny")),
                ("uncertain", TEXT, replace(ASSERTION, act="uncertain")),
                ("report", REPORT, ReportReading("assert", "individual", "attributed", *SAID,
                                                 tentative=False, possible=False))):
            vote = self.b.Binding(kind, SAID if kind == "report" else AT)
            panel = self.panel(vote, vote, self.direct)
            self.assertEqual(panel.classify(request(text)), expected)
            memory = Instances(panel)
            memory.reply(text, None, False)
            self.assertEqual(memory.facts, {})
            self.assertEqual(memory.last.status, "noted" if kind == "assume" else "withheld")
        self.prior.target.classify.assert_not_called()

    def test_agreement_never_overrides_address_validation(self):
        for at in ((3, 6, 5, -1, -1), (3, 6, 5, 3, -1), (3, 6, 4, 0, -1), (3, 8, 5, 0, -1),
                   (3, 6, 5, 0, 8), (LIMIT, 6, 5, 0, -1), (3, 6, 5, 2**80, -1)):
            bad = self.b.Binding("direct", at)
            self.assertIsNone(self.panel(bad, bad, self.direct).classify(TURN))
        for speaker in (-1, 2, 5, len(request(REPORT).tokens)):
            bad = self.b.Binding("report", SAID[:-1]+(speaker,))
            self.assertIsNone(self.panel(bad, bad, None).classify(request(REPORT)))

    def test_new_assertion_cannot_correct_a_record_or_overflow_the_store(self):
        memory = Instances(self.panel(self.direct, self.direct, None))
        memory.reply(TEXT, None, False)
        original = memory.facts["pia", "glin"]
        memory.reply(TEXT.replace("8", "9"), None, False)
        self.assertEqual(memory.last.status, "conflict")
        self.assertEqual(memory.facts, {("pia", "glin"): original})
        for i in range(63):
            name = "glin"+chr(97+i//26)+chr(97+i%26)
            memory.reply(TEXT.replace("glin", name), None, False)
        self.assertEqual(len(memory.facts), 64)
        full = memory.facts.copy()
        memory.reply(TEXT.replace("Pia", "Ann"), None, False)
        self.assertEqual(memory.last.status, "full")
        self.assertEqual(memory.facts, full)
