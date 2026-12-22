"""Synthetic checks of optional speaker inputs, ablations and checkpoints (ADR 0058)."""

from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import Speaker, SpeakerInput, request
from reader_registry import Registry


@unittest.skipUnless(find_spec("torch"), "optional speaker reader")
class PersonReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)

    def setUp(self):
        import torch
        import person_reader
        self.reader = person_reader
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.random.default_generator.manual_seed(11)
        self.vocab = {"says": 3, "holds": 4}
        self.example = SpeakerInput(request("dana quietly says lee's cask holds 7 pins."),
                                    frozenset({"dana", "lee", "paz"}))

    def test_inputs_add_only_exact_prior_people_at_their_current_addresses(self):
        swapped = SpeakerInput(request("quietly dana says lee's cask holds 7 pins."),
                               self.example.people)
        *base, people = self.reader.inputs(self.example, self.vocab)
        *other, moved = self.reader.inputs(swapped, self.vocab)
        self.assertEqual(base, other)
        self.assertEqual(people, [1, 0, 0, 1] + [0]*(LIMIT-4))
        self.assertEqual(moved, [0, 1, 0, 1] + [0]*(LIMIT-4))
        absent = SpeakerInput(self.example.turn, frozenset())
        self.assertEqual(self.reader.inputs(absent, self.vocab)[-1], [0]*LIMIT)

    def test_matched_initial_weights_and_only_enabled_channels_affect_logits(self):
        import torch
        models = {}
        for arm in ("masked", "memory", "grammar", "combined"):
            torch.random.default_generator.manual_seed(23)
            models[arm] = self.reader.Pointer(arm, self.vocab).eval()
        both = models["combined"]
        ids, ends, caps, people = [torch.tensor([a]) for a in self.reader.inputs(self.example, self.vocab)]
        tags = torch.randn(1, LIMIT, self.reader.TAGS).softmax(-1)
        blank_people, blank_tags = torch.zeros_like(people), torch.zeros_like(tags)
        with torch.inference_mode():
            for arm, model in models.items():
                with self.subTest(arm=arm):
                    torch.testing.assert_close(model.state_dict(), both.state_dict(), rtol=0, atol=0)
                    memory, grammar = arm in ("memory", "combined"), arm in ("grammar", "combined")
                    expected = both(ids, ends, caps, people if memory else blank_people,
                                    tags if grammar else blank_tags)
                    actual = model(ids, ends, caps, people, tags)
                    self.assertTrue(torch.equal(actual, expected))
                    hidden = model(ids, ends, caps, blank_people, tags)
                    untagged = model(ids, ends, caps, people, blank_tags)
                    self.assertEqual(not torch.equal(actual, hidden), memory)
                    self.assertEqual(not torch.equal(actual, untagged), grammar)
                    prob = actual.softmax(1)
                    self.assertEqual(prob.shape, (1, LIMIT+1))
                    self.assertEqual(prob[0, len(self.example.turn.tokens):LIMIT].sum().item(), 0.)
                    self.assertGreater(prob[0, LIMIT].item(), 0.)

    def test_english_distributions_are_frozen_and_skip_the_initial_marker(self):
        import torch
        import concept_reader
        base = concept_reader.English({"quietly": 4}, self.reader.TAGS).eval()
        net = self.reader.Pointer("grammar", self.vocab).eval()
        owner = self.reader.Reader(net, base)
        ids, ends = [torch.tensor([a]) for a in concept_reader.encode(self.example.turn.tokens, base.vocab)]
        expected = base.tags(base.contextualize(ids, ends)).softmax(-1)
        actual = self.reader.features(base, ids, ends)
        self.assertFalse(actual.requires_grad)
        self.assertEqual(actual.shape, (1, LIMIT, self.reader.TAGS))
        n = len(self.example.turn.tokens)
        torch.testing.assert_close(actual[:, :n], expected[:, 1:n+1])
        self.assertEqual(actual[:, n:].count_nonzero().item(), 0)
        with patch.object(net, "forward", wraps=net.forward) as forward:
            owner.classify(self.example)
        torch.testing.assert_close(forward.call_args.args[-1], actual)
        with self.assertRaises(ValueError):
            self.reader.features(concept_reader.English({}, self.reader.TAGS-1), ids, ends)

    def test_confidence_uses_the_decline_slot_and_never_returns_a_padded_position(self):
        import torch
        net = self.reader.Pointer("masked", self.vocab)
        reader = self.reader.Reader(net)
        for index, confidence, expected in ((0, .80, Speaker(0)), (1, .799, None), (1, .801, Speaker(1)),
                                            (len(self.example.turn.tokens), .99, None), (LIMIT, .99, None)):
            with self.subTest(index=index, confidence=confidence):
                logits = torch.full((1, LIMIT+1), -1e4)
                logits[0, 0 if index == LIMIT else LIMIT] = 0.
                logits[0, index] = torch.logit(torch.tensor(confidence))
                with patch.object(net, "forward", return_value=logits):
                    self.assertEqual(reader.classify(self.example), expected)

    def test_malformed_logits_do_not_select_a_speaker(self):
        import torch
        net = self.reader.Pointer("masked", self.vocab)
        reader = self.reader.Reader(net)
        for bad in (None, [[20., 0.]], torch.tensor([[20., 0.]]), torch.zeros(LIMIT+1),
                    torch.zeros(2, LIMIT+1), torch.zeros(1, LIMIT+1, dtype=torch.long)):
            with self.subTest(logits=bad), patch.object(net, "forward", return_value=bad):
                self.assertIsNone(reader.classify(self.example))

    def test_nonfinite_scores_cannot_select_a_speaker(self):
        import torch
        net = self.reader.Pointer("memory", self.vocab)
        reader = self.reader.Reader(net)
        for bad in (float("nan"), float("inf"), -float("inf")):
            logits = torch.zeros(1, LIMIT+1)
            logits[0, 0], logits[0, 1] = 20., bad
            with self.subTest(bad=bad), patch.object(net, "forward", return_value=logits):
                self.assertIsNone(reader.classify(self.example))

    def test_panel_needs_two_agreeing_addresses(self):
        voters = [Mock() for _ in range(3)]
        panel = self.reader.Panel(voters)
        a, b = Speaker(0), Speaker(1)
        for votes, expected in (((a, None, a), a), ((b, b, a), b),
                                ((a, b, None), None), ((None, a, None), None)):
            with self.subTest(votes=votes):
                for voter, result in zip(voters, votes, strict=True):
                    voter.classify.return_value = result
                self.assertEqual(panel.classify(self.example), expected)

    def test_dependency_must_match_condition_and_checkpoint_metadata(self):
        net = self.reader.Pointer("masked", self.vocab)
        with self.assertRaises(ValueError):
            self.reader.Reader(net, Mock())
        with self.assertRaises(ValueError):
            self.reader.Reader(self.reader.Pointer("combined", self.vocab))
        data = dict(version=1, arm="masked", seed=11, vocab=self.vocab, state=net.state_dict(), english=None)
        for key, invalid in (("version", 2), ("arm", "memory"), ("seed", 23), ("english", "unused")):
            with self.subTest(field=key), patch("torch.load", return_value={**data, key: invalid}):
                with self.assertRaises(ValueError):
                    self.reader.load(Path("synthetic"), "masked", 11)

    def test_registration_checks_each_english_dependency_and_other_arms_still_load(self):
        import torch
        import concept_reader
        root = Path(self.enterContext(TemporaryDirectory()))
        directory, english = root/"person-readers", root/"concept-readers"
        directory.mkdir()
        english.mkdir()
        base = concept_reader.English({"quietly": 4}, self.reader.TAGS)
        state = self.reader.Pointer("masked", self.vocab).state_dict()
        for seed in (11, 23, 47):
            path = english/f"replay-{seed}.pt"
            torch.save(dict(schema=1, arm="replay", seed=seed, acts=concept_reader.ACTS,
                            tags=self.reader.TAGS, vocab=base.vocab, state=base.state_dict()), path)
            digest = sha256(path.read_bytes()).hexdigest()
            for arm in ("masked", "memory", "grammar", "combined"):
                torch.save(dict(version=1, arm=arm, seed=seed, vocab=self.vocab, state=state,
                                english=digest if arm in ("grammar", "combined") else None),
                           directory/f"{arm}-{seed}.pt")
        registry = Registry()
        self.reader.register(registry, root)
        for arm in ("masked", "memory", "grammar", "combined"):
            panel = registry.bind("speaker", 1, name=arm).load()
            self.assertEqual(len(panel.models), 3)
            for reader in panel.models:
                self.assertEqual(reader.network.arm, arm)
                self.assertFalse(reader.network.training)
                self.assertEqual(reader.base is not None, arm in ("grammar", "combined"))
                if reader.base is not None:
                    self.assertFalse(reader.base.training)
        # A valid checkpoint for another seed still has the wrong hash for this one.
        (english/"replay-23.pt").write_bytes((english/"replay-11.pt").read_bytes())
        with self.assertRaisesRegex(ValueError, "Changed English"):
            self.reader.load(root, "combined", 23)
        for arm in ("grammar", "combined"):
            binding = registry.bind("speaker", 1, name=arm)
            self.assertIsNone(binding.load())
            self.assertIsNone(binding.classify(self.example))
        for arm in ("masked", "memory"):
            self.assertIsNotNone(registry.bind("speaker", 1, name=arm).load())
