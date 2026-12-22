"""ADR 0074. Synthetic controls for the cropped and attention readers."""

from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))

from concepts import LIMIT
from owned import interpret, request
from reader_registry import Registry


DIRECT = "Pia's glin holds 8 beads."
REPORT = "Ted says Pia's glin holds 8 beads."
ROOT = Path("synthetic")


def small_reader(arm):
    """A real reader with a synthetic parent and no checkpoint access."""
    import torch
    import amount_attention as reader
    from label_reader import Reader

    def frozen(root, kind, seed, *, reader_type):
        base = Reader({"holds": 3}, "both", {}, torch.zeros(4, 24))
        return reader_type(base, kind), "parent"

    with torch.random.fork_rng(devices=[]), patch.object(reader.old, "frozen", side_effect=frozen):
        torch.manual_seed(11)
        return reader.build(ROOT, arm, 11)[0]


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional amount readers")
class AmountReaderTests(unittest.TestCase):
    def setUp(self):
        import amount_attention
        import train_amount
        self.reader = amount_attention
        self.training = train_amount

    def test_local_recomputes_repetitions_and_preserves_punctuation_and_case(self):
        r = self.reader
        vocab, english = {"holds": 3}, {"beads": 4}
        for text, expected, offset in (
                ("Pia holds beads! "+DIRECT+" Beads?", DIRECT, 4),
                ("Rain? "+REPORT[:-1]+"! Rain.", REPORT[:-1]+"!", 2),
                (DIRECT+" Rain.", DIRECT, 0),
                ("Rain. "+DIRECT[:-1], DIRECT[:-1], 2),
                ("Maybe, "+DIRECT, "Maybe, "+DIRECT, 0)):
            turn, span = request(text), request(expected)
            with self.subTest(text=text):
                self.assertEqual(r.view(turn, "local"), (span, offset))
                self.assertEqual(r.encode(turn, vocab, english, "local"),
                                 (r.old.encode(span, vocab, english, "sentence"), offset))
                self.assertEqual(r.encode(turn, vocab, english, "attention"),
                                 (r.old.encode(turn, vocab, english, "sentence"), 0))

    def test_local_loses_a_separate_instruction_but_numbers_are_hidden_in_both(self):
        def features(text, arm):
            return self.reader.encode(request(text), {}, {"eight": 4}, arm)[0]

        changed = "Imagine what comes next. "+DIRECT
        self.assertEqual(features(changed, "local"), features(DIRECT, "local"))
        self.assertNotEqual(features(changed, "attention"), features(DIRECT, "attention"))
        for arm in self.reader.ARMS:
            self.assertEqual(features(DIRECT, arm), features(DIRECT.replace("8", "eight"), arm))
            self.assertEqual(features(DIRECT, arm), features(DIRECT.replace("8", "93"), arm))

    def test_no_vote_on_missing_multiple_or_inconsistent_amounts(self):
        r = self.reader
        for turn in (request("How many beads?"), request("8 beads and 3 pins."),
                     replace(request(DIRECT), quantities=((3, 8),))):
            for arm in r.ARMS:
                with self.assertRaises(ValueError):
                    r.encode(turn, {}, {}, arm)
                model = Mock(arm=arm, vocab={}, english={})
                self.assertIsNone(r.Local.classify(model, turn))
                model.assert_not_called()
        with self.assertRaises(ValueError):
            r.view(request(REPORT), "whole")

    def test_restore_all_addresses_before_voting_and_keep_absent_speaker(self):
        r = self.reader
        for statement, kind, at in ((DIRECT, "direct", (3, 6, 5, 0, -1)),
                                    (REPORT, "report", (5, 8, 7, 2, 0))):
            text = "It is wet. "+statement+" Rain!"
            turn = request(text)
            expected = tuple(i+4 if i >= 0 else i for i in at)
            for arm in r.ARMS:
                head = Mock(arm=arm, vocab={}, english={}, return_value=())
                vote = r.Binding(kind, at if arm == "local" else expected)
                with patch.object(r, "decode", return_value=vote):
                    result = r.Local.classify(head, turn)
                self.assertEqual(result.positions, expected)
                prior = Mock()
                panel = r.First([Mock(classify=Mock(return_value=v)) for v in (result, None, result)], prior)
                claim = interpret(turn, panel.classify(turn), text)
                self.assertEqual((claim.name, claim.amount, claim.unit, claim.owner, claim.speaker),
                                 ("glin", 8, "beads", "pia", "ted" if kind == "report" else None))
                prior.classify.assert_not_called()

    def test_padding_cannot_become_a_name_in_the_following_statement(self):
        r = self.reader
        turn = request("Rain. "+REPORT+" Lou agrees.")
        head = Mock(arm="local", vocab={}, english={}, return_value=())
        # The first padded row would point to Lou in the original turn.
        vote = r.Binding("report", (5, 8, 7, 2, len(request(REPORT).tokens)))
        with patch.object(r, "decode", return_value=vote):
            self.assertIsNone(r.Local.classify(head, turn))

    def test_batch_uses_each_amount_state_and_excludes_padding_from_both_heads(self):
        import torch
        r = self.reader
        net = small_reader("attention")
        turns = (request(DIRECT), request("Wet? "+REPORT))
        x = torch.tensor([r.encode(t, net.vocab, net.english, "attention")[0] for t in turns])
        # Supply known states to separate attention masking from the recurrent encoder.
        h = torch.linspace(-1, 1, len(turns)*LIMIT*64).reshape(len(turns), LIMIT, 64)
        h[x[:, :, 0] == 0] = 99
        with torch.no_grad(), patch.object(net.read, "forward", return_value=(h, None)):
            intents, roles = net(x)
            for i, t in enumerate(turns):
                active = h[i, :len(t.tokens)]
                anchor = active[t.quantities[0][0]]
                scores = net.keys(active) @ net.query(anchor) / 4
                summary = torch.cat([anchor, scores.softmax(0) @ active])
                torch.testing.assert_close(intents[i], net.intent(summary))
                torch.testing.assert_close(roles[i, :len(active)], net.pointer(active + net.context(summary)))
                self.assertTrue((roles[i, len(active):] < -1000).all())

    def test_local_control_and_attention_start_with_matching_heads_and_frozen_encoder(self):
        import torch
        local, attention = map(small_reader, ("local", "attention"))
        self.assertIsInstance(attention, self.reader.Attention)
        self.assertIs(type(local), self.reader.Local)
        for name, p in local.named_parameters():
            q = attention.get_parameter(name)
            self.assertTrue(torch.equal(p, q), name)
            self.assertNotEqual(p.data_ptr(), q.data_ptr())
            self.assertEqual(p.requires_grad, not name.startswith(("words.", "encoder.")))
            self.assertEqual(q.requires_grad, p.requires_grad)
        self.assertNotIn("external", attention.state_dict())
        for net in (local, attention):
            x, _ = self.reader.encode(request(DIRECT), net.vocab, net.english, net.arm)
            with torch.no_grad():
                intent, links = net(torch.tensor([x]))
            self.assertEqual(intent.shape, (1, len(self.reader.KINDS)))
            self.assertEqual(links.shape, (1, LIMIT, 5))

    def test_training_preserves_the_full_arm_and_only_offsets_nonnegative_roles(self):
        import numpy as np
        from train_qualifiers import arrays
        data = self.training.arrays({}, {}, n=3)
        x, y, audit = data["attention"]
        old_x, old_y, old_audit = arrays({}, {}, n=3)["sentence"]
        np.testing.assert_array_equal(x, old_x)
        np.testing.assert_array_equal(y, old_y)
        self.assertEqual(audit, old_audit)
        u, v, crop = data["local"]
        self.assertEqual(crop["counts"], [6, 12, 3, 3, 3, 3, 6])
        self.assertEqual(crop["digest"], sha256(u.tobytes()+v.tobytes()).hexdigest())
        self.assertFalse(u[:, :, -1].any())
        offset = (x[:, :, 0] == 2).argmax(1) - (u[:, :, 0] == 2).argmax(1)
        self.assertTrue((offset == 0).any() and (offset > 0).any())
        np.testing.assert_array_equal(y[:, 0], v[:, 0])
        np.testing.assert_array_equal(y[:, 1:], np.where(v[:, 1:] < 0, -1, v[:, 1:] + offset[:, None]))

    def test_training_rejects_roles_before_and_after_the_measurement(self):
        t = request("Rain. "+DIRECT+" Wet.")
        for wrong in (0, len(t.tokens)-2):
            with patch.object(self.training, "examples", return_value=[(t, 1, (wrong, 8, 7, 2, -1))]):
                with self.assertRaisesRegex(ValueError, "outside training span"):
                    self.training.arrays({}, {}, n=1)

    def test_one_existing_checkpoint_stops_both_arms_before_any_fit(self):
        r = self.reader
        last = r.path(r.DIRECTORY.parent, "attention", 47)
        with (patch.object(Path, "exists", autospec=True, side_effect=lambda file: file == last),
              patch.object(r, "build", side_effect=AssertionError("Opened a parent checkpoint")),
              patch.object(self.training, "fit") as fit):
            with self.assertRaises(FileExistsError):
                self.training.train("cpu", audit_only=False)
            fit.assert_not_called()

    def test_loader_checks_model_identity_frozen_weights_and_finite_parameters(self):
        import torch
        r = self.reader
        for arm, seed in (("sentence", 11), ("attention", 7)):
            with self.assertRaises(ValueError):
                r.path(ROOT, arm, seed)
        net = small_reader("attention")
        meta = r.metadata("attention", 11, "parent", "data")
        saved = dict(meta, state=net.state_dict())
        with (patch.object(r, "build", return_value=(net, "parent")),
              patch.object(torch, "load", return_value=deepcopy(saved)) as read):
            def load():
                return r.load(ROOT, "attention", 11, "data")

            self.assertFalse(load().training)
            read.assert_called_once_with(ROOT/"amount-readers"/"attention-11.pt",
                                         weights_only=True, map_location="cpu")
            for field in ("architecture", "arm", "seed", "parent", "examples"):
                read.return_value = dict(saved, **{field: "different"})
                with self.subTest(field=field), self.assertRaises(ValueError):
                    load()
            for key, value in (("words.weight", 1.), ("context.weight", float("nan"))):
                read.return_value = deepcopy(saved)
                read.return_value["state"][key].fill_(value)
                with self.assertRaises(ValueError):
                    load()

    def test_registration_captures_each_digest_and_retains_fallback(self):
        r = self.reader
        registry = Registry()
        prior = Mock()
        registry.register("owners", 1, "prior", lambda: prior)
        audits = {arm: dict(digest=arm+"-data") for arm in r.ARMS}
        with patch.object(r, "load", return_value=Mock(classify=Mock(return_value=None))) as load:
            r.register(registry, ROOT, prior, audits)
            self.assertEqual(registry.active("owners"), "prior")
            load.assert_not_called()
            for arm in r.ARMS:
                audits[arm]["digest"] = "changed"
                load.reset_mock()
                panel = registry.bind("owners", 1, name="amount-"+arm).load()
                self.assertEqual(load.call_args_list, [call(ROOT, arm, s, arm+"-data") for s in (11, 23, 47)])
                for turn in (request(DIRECT), request("How many beads?")):
                    self.assertIs(panel.classify(turn), prior.classify.return_value)
                    prior.classify.assert_called_with(turn)
