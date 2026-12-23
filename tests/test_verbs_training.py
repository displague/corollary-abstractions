"""Training-only supervision, external lookup and shared reader contracts."""

from collections import Counter, namedtuple
from dataclasses import replace
from hashlib import sha256
import json
from math import sqrt
from random import Random
from unittest import TestCase
from unittest.mock import MagicMock, Mock, mock_open, patch

import torch

from experiments.owner_replay import observer_model as model, observer_vote as vote
from experiments.owner_replay import verbs_cache as cache, verbs_fit as verbs


class TrainingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(verbs.examples())
        cls.vocab = verbs.vocabulary(cls.rows)

    def test_frozen_training_roster(self):
        ledger = json.loads((verbs.fit.ROOT / "verbs_fit.json").read_bytes())
        self.assertEqual(verbs.ARM, ("words",))
        self.assertEqual(verbs.learn.SEEDS, (11, 23, 47))
        self.assertEqual(set(ledger["weights"]), {"words-11", "words-23", "words-47"})
        self.assertEqual({w["parameters"] for w in ledger["weights"].values()}, {9545})
        self.assertEqual(ledger["source"], verbs.fit.fingerprint(self.rows))
        self.assertEqual(ledger["examples"], len(self.rows))
        self.assertEqual(len(self.rows), 1000)
        self.assertEqual(verbs.ACTS, ("now", "limit", "review_now", "review_limit", "other"))
        self.assertEqual(verbs.ROLES, ("owner", "box", "mine", "theirs"))
        for start in (0, 80):
            self.assertEqual(Counter(r.act for r in self.rows[start:start+80]), {i: 20 for i in range(4)})
        self.assertEqual(Counter(r.act for r in self.rows[160:]), {0: 124, 1: 124, 4: 592})

    def test_all_placements_distinguish_null_unsupervised_and_pointed_words(self):
        self.assertEqual(set(self.vocab.values()), set(range(4, 158)))
        rng = Random(23)
        placements = Counter()
        for row in self.rows:
            tokens, slots = verbs.render(row, rng)
            ids, _ = verbs.learn.encode(tokens, self.vocab, "words")
            for role, pos in zip(verbs.ROLES, slots, strict=True):
                if role not in row.supervised:
                    self.assertEqual(pos, verbs.fit.IGNORE)
                elif "{"+role+"}" not in row.text:
                    self.assertEqual(pos, 0)
                else:
                    self.assertTrue(1 <= pos <= len(tokens))
                    self.assertEqual(ids[pos], verbs.learn.UNKNOWN)
            if row.act in (2, 3):
                self.assertEqual(len(set(slots)), 4)
                self.assertTrue(all(pos > 0 for pos in slots))
            else:
                self.assertEqual(slots[2:], [0, 0])
            placements[tuple(min(1, max(-1, p)) for p in slots)] += 1
        self.assertEqual(placements, {(1, 1, 1, 1): 80, (1, 1, 0, 0): 400, (1, -1, 0, 0): 288,
                                      (0, -1, 0, 0): 32, (-1, -1, 0, 0): 200})

    def test_swapping_speaker_order_swaps_only_the_corresponding_addresses(self):
        row = verbs.fit.Example("{judge} {theirs} but I {mine} {owner} {box} {n} {items}", 2,
                                "now", verbs.ROLES)
        alternate = replace(row, text="I {mine} but {judge} {theirs} {owner} {box} {n} {items}")
        a, first = verbs.render(row, Random(11))
        b, second = verbs.render(alternate, Random(11))
        self.assertEqual((first, second), ([6, 7, 5, 2], [6, 7, 2, 5]))
        self.assertEqual([a[p-1] for p in first], [b[p-1] for p in second])
        self.assertTrue(a[7].isdecimal())
        for bad in ("", "word " * verbs.learn.WIDTH):
            with self.assertRaises(ValueError):
                verbs.render(replace(row, text=bad), Random(11))


class CacheTests(TestCase):
    def test_paired_directions_are_normalized_and_reverse_sign(self):
        self.assertEqual(cache.grams("aaaa"), {"^aa": 1/sqrt(6), "aaa": 2/sqrt(6), "aa$": 1/sqrt(6)})
        direction = cache.character_direction([("aaaa", "bbb")])
        self.assertAlmostEqual(sum(v*v for v in direction.values()), 1)
        self.assertEqual(cache.character_direction([("bbb", "aaaa")]), {k: -v for k, v in direction.items()})
        vectors = torch.tensor([[2., 0.], [0., 1.], [0., 3.], [0., 0.]])
        torch.testing.assert_close(cache.project(vectors), torch.tensor([1., 1.])/sqrt(2))

    def test_cache_scores_bare_words_in_batches_with_distinct_identity_and_domain_columns(self):
        lexicon = {"yes": [1, 0], "new": [0, 1], "no": [-1, 0]}
        vectors = {"yes": [1, 0], "new": [1, 0], "no": [-1, 0]}
        batches = []

        def encode(requests):
            words = []
            for tokens, spans in requests:
                word, = tokens
                self.assertEqual(spans, ())
                words.append(word)
            batches.append(words)
            return [torch.tensor([vectors[w]]) for w in words]

        encoder = Mock(side_effect=encode, info={"model": "stub"})
        directory = MagicMock()
        writer = mock_open()
        (directory / "scores.dat").open = writer
        with (patch.object(cache.participant_lexicon, "load", return_value=lexicon),
              patch.object(cache.role_vectors, "Encoder", return_value=encoder),
              patch.object(cache, "BATCH", 2), patch.object(cache, "CONTRASTS", (("yes", "no"),))):
            ledger = cache.build(directory)
        self.assertEqual(batches, [["yes", "no"], ["new", "no"], ["yes"]])
        writer.assert_called_once_with("xb")
        raw, = writer.return_value.write.call_args.args
        self.assertEqual((ledger["words"], ledger["bytes"], ledger["sha256"]),
                         (3, len(raw), sha256(raw).hexdigest()))
        new, no, yes = json.loads(raw)
        self.assertEqual(new, ["new", 1., 0., 0., 0])
        self.assertEqual(no, ["no", -1., -0.707107, -1., -1])
        self.assertEqual(yes, ["yes", 1., 0.707107, 1., 1])

    def test_missing_contrasts_stop_before_encoder_setup(self):
        ledger = json.loads((verbs.fit.ROOT / "verbs_cache.json").read_bytes())
        self.assertEqual(tuple(map(tuple, ledger["training"])), cache.CONTRASTS)
        self.assertEqual(len({w for pair in cache.CONTRASTS for w in pair}), 16)
        with (patch.object(cache.participant_lexicon, "load", return_value={}),
              patch.object(cache.role_vectors, "Encoder") as encoder):
            with self.assertRaisesRegex(ValueError, "Missing training verbs"):
                cache.build(MagicMock())
            encoder.assert_not_called()


Review = namedtuple("Review", "act owner box mine theirs")


def voter(act, addresses):
    scores = torch.zeros(1, 5)
    scores[0, act] = 1
    pointers = torch.zeros(1, 32, 4)
    for role, address in enumerate(addresses):
        pointers[0, address, role] = 1
    return Mock(arm="words", vocab={}, return_value=(scores, pointers))


class SharedReaderTests(TestCase):
    def test_shared_loader_rejects_an_observer_schema_for_a_verb_reader(self):
        rows = [verbs.fit.Example("{owner} has {n} in {box}", 0, "now", verbs.ROLES)]
        source = verbs.fit.fingerprint(rows)
        payload = b"synthetic"
        receipt = dict(bytes=len(payload), sha256=sha256(payload).hexdigest())
        ledger = json.dumps(dict(source=source, weights={"words-11": receipt}))
        root, directory = MagicMock(), MagicMock()
        (root / "ledger").read_text.return_value = ledger
        path = directory / "words-11.pt"
        path.name = "words-11.pt"
        path.is_symlink.return_value = False
        path.is_file.return_value = True
        path.stat.return_value = Mock(st_nlink=1, st_size=len(payload))
        path.read_bytes.return_value = payload
        directory.iterdir.return_value = [path]
        args = (directory, "ledger", sha256(ledger.encode()).hexdigest(), rows, {},
                {"words-11"}, verbs.ROLES, verbs.ACTS)
        metadata = dict(source=source, vocab={}, roles=verbs.ROLES, acts=verbs.ACTS,
                        arm="words", seed=11, state={})
        with (patch.object(model.fit, "ROOT", root), patch.object(torch, "load") as load,
              patch.object(model.learn, "Reader") as reader):
            for mismatch in (dict(roles=model.fit.ROLES), dict(acts=model.fit.ACTS)):
                load.return_value = dict(metadata, **mismatch)
                with self.assertRaisesRegex(ValueError, "metadata"):
                    model.load_files(*args)
            reader.assert_not_called()
            load.return_value = metadata
            self.assertEqual(set(model.load_files(*args)), {"words-11"})
            reader.return_value.load_state_dict.assert_called_once_with({})

    def test_python_and_fused_votes_keep_custom_labels_roles_and_splits(self):
        voters = [voter(3, (1, 4, 3, 0)), voter(3, (1, 4, 3, 2)), voter(1, (2, 4, 1, 1))]
        panel = model.Panel(voters, acts=verbs.ACTS, reading=Review)
        result = vote.Votes()
        result.choices[:] = 3, 1, 4, 3, 255
        call = Mock(return_value=result)
        fused = vote.Fused(panel, object(), call, acts=verbs.ACTS, reading=Review)
        tokens = ["Z", "a", "b", "box"]
        expected = Review("review_limit", 1, 4, 3, None)
        for reader in (panel, fused):
            self.assertEqual(reader(tokens), expected)
            self.assertEqual(reader([]), Review(None, None, None, None, None))
        result.status = 1
        self.assertEqual(fused(tokens), expected)
        self.assertEqual((fused.calls, fused.fallbacks), (2, 1))
        self.assertEqual([m.call_count for m in voters], [2, 2, 2])
        voters[0].return_value[0].fill_(float("nan"))
        self.assertEqual(panel(tokens), Review(None, None, None, None, None))

    def test_custom_panel_qualification_propagates_schema_to_both_backends(self):
        fits = {}
        for seed in verbs.learn.SEEDS:
            m = voter(2, (1, 2, 3, 4))
            m.weights = model.native.Weights()
            m.reference = voter(2, (1, 2, 3, 4))
            fits[f"words-{seed}"] = m
        raw = vote.Votes()
        raw.choices[:] = 2, 1, 2, 3, 4
        with (patch.object(model, "approval"), patch.object(model.native, "BINARY"),
              patch.object(model.scope_native, "probes", return_value=["A b c d"]),
              patch.object(vote.c, "CDLL") as library):
            library.return_value.corollary_choice_vote_v1.return_value = raw
            panels = vote.qualify_panels(fits, verbs.ARM, acts=verbs.ACTS, reading=Review)
        self.assertEqual(set(panels), {"words"})
        individual, fused = panels["words"]
        self.assertEqual(fused.qualification, {"calls": 1, "retries": 0})
        self.assertEqual((fused.calls, fused.fallbacks), (0, 0))
        for reader in (individual, fused.reference, fused):
            self.assertEqual(reader(["A", "b", "c", "d"]), Review("review_now", 1, 2, 3, 4))
