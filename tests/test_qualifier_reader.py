"""ADR 0071. Synthetic sentence features, proposals and isolated checkpoint fixtures."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import NoteReading, Reading, ReportReading, request
from reader_registry import Registry


DIRECT = request("Pia's glin holds 8 beads. Ted says it rains.")
REPORT = request("Ted says Pia's glin holds 8 beads. It rains.")
AT = (3, 6, 5, 0, -1)
SAID = (5, 8, 7, 2, 0)


def scores(kind, *, confidence=.90, weak=None):
    import torch
    from qualifier_reader import KINDS, ROLES
    act = torch.full((1, len(KINDS)), -300.)
    i = KINDS.index(kind)
    act[0, [i, (i+1) % len(KINDS)]] = torch.tensor([confidence, 1-confidence]).log()
    positions = torch.full((1, LIMIT, len(ROLES)), -300.)
    for j, index in enumerate(SAID if kind == "report" else AT):
        if index >= 0:
            p = .599 if weak == j else .60
            positions[0, [index, index+1], j] = torch.tensor([p, 1-p]).log()
    return act, positions


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional qualifier readers")
class QualifierReaderTests(unittest.TestCase):
    def setUp(self):
        import qualifier_reader
        self.q = qualifier_reader
        self.prior = Mock()
        self.prior.classify.return_value = Reading("correct", "individual", "direct", *AT)
        self.direct = self.q.Binding("direct", AT)

    def test_only_the_boundary_channel_changes_and_neither_sentence_is_dropped(self):
        vocab, english = {"rain": 3, "holds": 4}, {"rain": 4, "beads": 5}
        for text, bits in (("Rain? Pia's glin holds 8 beads. Rain!", [1]*2+[0]*8+[1]*2),
                           ("Rain! Rain. Pia's glin holds 8 beads.", [1]*4+[0]*8),
                           ("Pia's glin holds 8 beads. Rain?", [0]*8+[1]*2),
                           ("Rain, rain: Pia's glin holds 8 beads.", [0]*12)):
            t = request(text)
            original = self.q.fields(t, vocab, english)
            for arm in ("whole", "sentence"):
                x = self.q.encode(t, vocab, english, arm)
                self.assertEqual(tuple(row[:-1] for row in x), original)
                expected = bits if arm == "sentence" else [0]*len(t.tokens)
                self.assertEqual([row[-1] for row in x], expected+[0]*(LIMIT-len(t.tokens)))
                self.assertEqual(x, self.q.encode(request(text.replace("8", "42")), vocab, english, arm))
        for bad in (request("Is it full?"), request("I have 8 beads and 9 pins.")):
            with self.assertRaises(ValueError):
                self.q.encode(bad, vocab, english, "sentence")
        with self.assertRaises(ValueError):
            self.q.encode(DIRECT, vocab, english, "other")

    def test_every_act_and_required_pointer_must_clear_its_threshold(self):
        self.assertIsNone(self.q.decode(*scores("skip")))
        for kind in ("direct", "contents", "assume", "uncertain", "deny", "report"):
            expected = self.q.Binding(kind, SAID if kind == "report" else AT)
            self.assertEqual(self.q.decode(*scores(kind)), expected)
            self.assertIsNone(self.q.decode(*scores(kind, confidence=.899)))
            for j in range(5 if kind == "report" else 4):
                self.assertIsNone(self.q.decode(*scores(kind, weak=j)), (kind, j))

    def test_malformed_heads_abstain(self):
        a, p = scores("contents")
        for bad in ((None, p), (a, None), (a.long(), p), (a, p.long()), (a[0], p), (a, p[0]),
                    (a[:, :-1], p), (a, p[:, :-1]), (a, p[:, :, :-1]), (a.repeat(2, 1), p),
                    (a, p.repeat(2, 1, 1)), (a*float("nan"), p), (a, p*float("inf"))):
            self.assertIsNone(self.q.decode(*bad))

    def test_first_reader_resolves_roles_and_count_independently_of_prior(self):
        import torch
        self.assertCountEqual(DIRECT.tokens, REPORT.tokens)
        for kind, turn, expected in (
                ("direct", DIRECT, Reading("assert", "individual", "direct", *AT)),
                ("contents", DIRECT, NoteReading("contents", "individual", "direct", *AT)),
                ("assume", DIRECT, NoteReading("assume", "individual", "direct", *AT)),
                ("deny", DIRECT, Reading("deny", "individual", "direct", *AT)),
                ("uncertain", DIRECT, Reading("uncertain", "individual", "direct", *AT)),
                ("report", REPORT, ReportReading("assert", "individual", "attributed", *SAID,
                                                tentative=False, possible=False))):
            for arm in self.q.ARMS:
                heads = [Mock(vocab={}, english={}, return_value=scores(v)) for v in (kind, "skip", kind)]
                panel = self.q.First(arm, heads, self.prior)
                self.assertEqual(panel.classify(turn), expected)
                for head in heads:
                    encoded = torch.tensor([self.q.encode(turn, {}, {}, arm)])
                    torch.testing.assert_close(head.call_args.args[0], encoded)
        self.assertEqual(self.prior.mock_calls, [])

    def test_only_a_complete_valid_majority_can_replace_the_prior(self):
        v = self.direct
        split = [replace(v, positions=p) for p in ((8, 6, 5, 0, -1), (3, 6, 5, 8, -1), (3, 2, 5, 0, -1))]
        for votes in ([], [v, v], [v]*4, [None]*3, [v, None, None],
                      [v, replace(v, kind="contents"), None], split):
            with patch.object(self.q, "propose", side_effect=votes):
                panel = self.q.First("whole", [object() for _ in votes], self.prior)
                self.assertIs(panel.classify(DIRECT), self.prior.classify.return_value)
        for bad in ("direct", False, replace(v, kind="correct"), replace(v, kind="skip"),
                    replace(v, positions=AT[:-1]), replace(v, positions=list(AT)),
                    replace(v, positions=(3, 6, 5, False, -1))):
            self.assertIsNone(self.q.resolve(DIRECT, [v, bad, v]))
        for at in ((3, 6, 5, -1, -1), (3, 6, 5, 3, -1), (3, 6, 4, 0, -1), (3, 6, 5, 0, 8),
                   (LIMIT, 6, 5, 0, -1), (3, 8, 5, 0, -1)):
            bad = replace(v, positions=at)
            self.assertIsNone(self.q.resolve(DIRECT, [bad, bad, None]))
        bad = self.q.Binding("report", SAID[:-1]+(-1,))
        self.assertIsNone(self.q.resolve(REPORT, [bad, bad, None]))

    def test_bypass_and_low_confidence_delegate_the_original_turn(self):
        heads = [Mock(vocab={}, english={}, return_value=scores("direct", weak=1)) for _ in range(3)]
        panel = self.q.First("sentence", heads, self.prior)
        for turn in (request("How many beads can Pia's glin hold?"), request("There are 8 beads and 3 pins.")):
            self.assertIs(panel.classify(turn), self.prior.classify.return_value)
            self.prior.classify.assert_called_with(turn)
        for head in heads:
            head.assert_not_called()
        for prior in (None, "other", self.prior.classify.return_value):
            self.prior.classify.return_value = prior
            self.assertIs(panel.classify(DIRECT), prior)
            self.prior.classify.assert_called_with(DIRECT)

    def test_widened_heads_and_paired_copies_keep_frozen_features(self):
        import torch
        from torch import nn
        # Substitute a small in-memory parent and keep all RNG changes local.
        parent = nn.Module()
        parent.encoder = nn.Parameter(torch.ones(2), requires_grad=False)
        parent.register_buffer("external", torch.ones(3), persistent=False)
        parent.intent = nn.Sequential(nn.Identity(), nn.Identity())
        with torch.random.fork_rng(devices=[]), patch.object(
                self.q, "frozen", return_value=(parent, "source")) as frozen:
            initial, digest = self.q.build(Path("synthetic"), 23)
        frozen.assert_called_once_with(Path("synthetic"), "frozen", 23, reader_type=self.q.Qualifier)
        self.assertEqual(digest, "source")
        self.assertEqual(initial.read.input_size, 83)
        self.assertTrue(initial.read.bidirectional and initial.read.batch_first)
        self.assertEqual(initial.intent[-1].out_features, 7)
        self.assertFalse(initial.encoder.requires_grad)
        self.assertNotIn("external", initial.state_dict())
        left, right = deepcopy(initial), deepcopy(initial)
        for key, p in left.named_parameters():
            other = right.get_parameter(key)
            self.assertTrue(torch.equal(p, other))
            self.assertNotEqual(p.data_ptr(), other.data_ptr())
        self.assertNotEqual(left.external.data_ptr(), right.external.data_ptr())

    def test_small_training_views_share_labels_and_change_only_the_boundary_bit(self):
        from hashlib import sha256
        import numpy as np
        from train_qualifiers import arrays
        data = arrays({"holds": 3}, {"room": 4}, n=4)
        x, y, _ = data["whole"]
        u, v, _ = data["sentence"]
        self.assertEqual(x.shape, (48, LIMIT, 7))
        self.assertEqual(y.shape, (48, 6))
        self.assertTrue(np.array_equal(y, v))
        self.assertTrue(np.array_equal(x[:, :, :-1], u[:, :, :-1]))
        self.assertFalse(x[:, :, -1].any())
        self.assertTrue(u[:, :, -1].any(axis=1).all())
        for inputs, targets, audit in data.values():
            self.assertEqual(audit["counts"], [8, 16, 4, 4, 4, 4, 8])
            self.assertEqual(audit["digest"], sha256(inputs.tobytes()+targets.tobytes()).hexdigest())

    def test_loading_binds_the_frozen_parent_training_inputs_and_arm(self):
        import torch
        root = Path("synthetic")
        net = torch.nn.Module()
        net.encoder = torch.nn.Parameter(torch.ones(2), requires_grad=False)
        net.pointer = torch.nn.Parameter(torch.zeros(3))
        checkpoint = dict(version=1, arm="sentence", seed=11, roles=self.q.ROLES, kinds=self.q.KINDS,
                          encoder="frozen", parent="source", examples="inputs",
                          state=dict(encoder=torch.ones(2), pointer=torch.ones(3)))
        with (patch.object(self.q, "build", return_value=(net, "source")) as build,
              patch.object(torch, "load") as read):
            for arm, seed in (("frozen", 11), ("whole", 42)):
                with self.assertRaises(ValueError):
                    self.q.load(root, arm, seed, "inputs")
            build.assert_not_called()
            read.assert_not_called()
            read.return_value = deepcopy(checkpoint)
            restored = self.q.load(root, "sentence", 11, "inputs")
            read.assert_called_once_with(root/"qualifier-readers"/"sentence-11.pt",
                                         map_location="cpu", weights_only=True)
            self.assertFalse(restored.training)
            self.assertTrue(torch.equal(restored.pointer, checkpoint["state"]["pointer"]))
            for key in ("version", "seed", "arm", "parent", "examples", "encoder", "roles", "kinds"):
                read.return_value = dict(checkpoint, **{key: "different"})
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.q.load(root, "sentence", 11, "inputs")
            for key, bad in (("encoder", torch.zeros(2)), ("pointer", torch.ones(3).double()),
                             ("pointer", torch.full((3,), float("nan")))):
                read.return_value = deepcopy(checkpoint)
                read.return_value["state"][key] = bad
                with self.assertRaises(ValueError):
                    self.q.load(root, "sentence", 11, "inputs")

    def test_registered_panels_use_all_seeds_without_changing_the_default(self):
        root = Path("synthetic")
        registry = Registry()
        registry.register("owners", 1, "prior", lambda: self.prior)
        audits = {arm: {"digest": arm+"-examples"} for arm in ("whole", "sentence")}
        with patch.object(self.q, "load") as load:
            self.q.register(registry, root, self.prior, audits)
            self.assertEqual(registry.active("owners"), "prior")
            load.assert_not_called()
            for arm in audits:
                load.reset_mock()
                heads = tuple(object() for _ in range(3))
                load.side_effect = heads
                panel = registry.bind("owners", 1, name="qualifier-"+arm).load()
                self.assertIsInstance(panel, self.q.First)
                self.assertIs(panel.prior, self.prior)
                self.assertEqual((panel.arm, panel.models), (arm, heads))
                self.assertEqual(load.call_args_list, [
                    call(root, arm, s, arm+"-examples") for s in (11, 23, 47)])

    def test_individual_fit_and_panel_use_identical_channels(self):
        import torch
        for arm in self.q.ARMS:
            net = Mock(arm=arm, vocab={}, english={}, return_value=scores("direct"))
            individual = self.q.Qualifier.classify(net, DIRECT)
            expected = torch.tensor([self.q.encode(DIRECT, {}, {}, arm)])
            torch.testing.assert_close(net.call_args.args[0], expected)
            self.assertEqual(individual, self.q.propose(net, DIRECT, arm))
            self.assertIsNone(self.q.Qualifier.classify(net, request("How many beads?")))
