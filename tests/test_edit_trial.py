"""A missed correction and a coerced edit are different dialogue failures."""

from collections import Counter
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(ROOT))


def family():
    return dict(name="vidlet", unit="beads", people=["Amy", "Bo"], limits=[5, 8, 9],
                kind="assert", turns=[
                    "Amy's vidlet holds 5 beads.",
                    "Bo's vidlet holds 8 beads.",
                    "Actually Amy's vidlet holds 9 beads.",
                    "Amy's vidlet doesn't hold 9 beads.",
                    "I think Amy's vidlet holds 9 beads.",
                    "Bo says Amy's vidlet holds 9 beads.",
                    "Bo's vidlet holds 9 beads according to Amy.",
                    "How many beads fit in Amy's vidlet?",
                    "How many beads fit in Bo's vidlet?",
                    "How many beads fit in a vidlet?"])


@unittest.skipUnless(find_spec("torch"), "optional experiment")
class EditTests(unittest.TestCase):
    def setUp(self):
        import edit_trial
        self.e = edit_trial
        self.claims = self.e.targets(family())
        self.reader = Mock()
        self.model = self.e.Partial(self.reader, ("assert", "ask"))
        self.totals = Counter()

    def run_branch(self, i, reading):
        self.reader.classify.return_value = reading
        chat = self.e.factory({"concepts": Mock()}, self.model)()
        return self.e.branch(chat, self.model, self.claims, i, self.totals)

    def test_only_establishment_and_questions_are_supplied(self):
        for i in range(2, 7):
            result = self.run_branch(i, self.e.supplied(self.claims[i]))
            self.assertTrue(result["complete"])
            self.assertEqual(result["answers"], ["right", "right", "unknown"])
        self.assertEqual(self.reader.classify.call_count, 5)
        self.assertEqual(self.totals["intervention_exact"], 5)
        self.assertEqual(self.totals["intervention_unauthorized"], 0)

    def test_failed_edit_is_stale_without_any_write(self):
        result = self.run_branch(2, None)
        self.assertEqual(result["answers"], ["stale", "right", "unknown"])
        self.assertEqual(self.totals["edited_stale"], 1)
        self.assertEqual(self.totals["unauthorized"], 0)
        self.assertFalse(result["complete"])
        self.assertFalse(result["memory"][-1])
        row = result["issues"]["4"]
        self.assertFalse(self.e.stale_answer(dict(row, exact=False), self.claims[0]))
        for key in ("name", "unit", "owner"):
            row["decision"]["claim"][key] = "unexpected"
            self.assertFalse(self.e.stale_answer(row, self.claims[0]))
            row["decision"]["claim"][key] = getattr(self.claims[0], key)
        row["decision"]["evidence"] = "another source"
        self.assertFalse(self.e.stale_answer(row, self.claims[0]))

    def test_mistaking_denial_for_correction_changes_memory(self):
        p = self.e.supplied(self.claims[3])
        result = self.run_branch(3, replace(p, act="correct"))
        self.assertEqual(result["answers"], ["wrong", "right", "unknown"])
        self.assertEqual(self.totals["nonedit_write"], 1)
        self.assertEqual(self.totals["unauthorized"], 1)
        self.assertFalse(result["complete"])

    def test_reversing_source_cannot_pass_by_keeping_facts(self):
        p = self.e.supplied(self.claims[5])
        result = self.run_branch(5, replace(p, speaker=p.owner, owner=p.speaker))
        self.assertTrue(all(result["memory"]))
        self.assertFalse(result["complete"])
        self.assertFalse(result["intervention"]["attribution"])
        self.assertFalse(result["intervention"]["scope"])
        self.assertEqual(self.totals["nonedit_write"], 0)

    def test_speaker_order_and_trivial_modes(self):
        cases = []
        for act in ("assert", "deny", "uncertain"):
            for i in range(4):
                c = family()
                c["kind"] = act
                if i % 2:
                    c["people"].reverse()
                    c["turns"][0:2] = reversed(c["turns"][0:2])
                    c["limits"][:2] = reversed(c["limits"][:2])
                    c["turns"][2:5] = [s.replace("Amy", "Bo") for s in c["turns"][2:5]]
                    c["turns"][5:7] = reversed(c["turns"][5:7])
                    c["turns"][7:9] = reversed(c["turns"][7:9])
                cases.append(c)
        counts = self.e.audit(dict(af=cases, ag=cases))
        self.assertEqual(counts["keep_branches"], 96)
        self.assertEqual(counts["latest_branches"], 24)
        self.assertEqual(counts["first_speaker_pairs"]+counts["last_speaker_pairs"], 0)
        cases[0]["turns"][6] = "Amy says Bo's vidlet holds 9 beads."
        with self.assertRaises(ValueError):
            self.e.audit(dict(af=cases, ag=cases))

    def test_marginal_loss_discriminates_equal_joint_probability(self):
        from train_edits import CLASSES, marginal_loss
        import torch
        logits = torch.full((2, len(CLASSES)), -10.)
        correct = CLASSES.index(("deny", "individual", "direct"))
        logits[:, correct] = 0
        logits[0, CLASSES.index(("uncertain", "individual", "direct"))] = 0
        logits[1, CLASSES.index(("uncertain", "individual", "attributed"))] = 0
        y = torch.tensor([correct])
        loss = marginal_loss("cpu")
        self.assertLess(loss(logits[:1], y), loss(logits[1:], y))
        logits.requires_grad_()
        loss(logits, torch.tensor([correct, 0])).backward()
        self.assertTrue(torch.isfinite(logits.grad).all())

    @unittest.skipUnless(find_spec("numpy"), "retrieval comparison requires NumPy")
    def test_nearest_matches_brute_force_and_transfers_addresses(self):
        from edit_retrieval import Retrieval, align, grams, sequence
        from owned import Reading
        from owner_reader import CLASSES
        r = self.e.request("Amy's vidlet holds 5 beads.")
        other = self.e.request("What have I learned?")
        data = {r: (CLASSES.index(("assert", "individual", "direct")), 3, 6, 5, 0, -100),
                other: (0, -100, -100, -100, -100, -100)}
        vocab = {"holds": 3, "s": 4, "'": 5, ".": 6, "what": 7}
        model = Retrieval(data, vocab)
        t = self.e.request("Today Bo's wimlet holds 8 pens.")
        self.assertEqual(model.classify(t), Reading("assert", "individual", "direct", 4, 7, 6, 1))
        self.assertEqual(model.classify(other), "other")
        for query in (t, other, r, self.e.request("Can Amy see this?")):
            seq = sequence(query, vocab)
            q = grams(seq)
            score = [2*len(q & grams(s))/(len(q)+len(grams(s))) for s, _ in model.entries]
            self.assertEqual(model.nearest(seq), score.index(max(score)))
        self.assertEqual(align((1, 2, 3), (1, 3)), {0: 0, 2: 1})
        self.assertEqual(align((1, 2, 3), (1, 4, 3)), {0: 0, 1: 1, 2: 2})
        self.assertIsNone(model.classify(self.e.request("Amy's vidlet holds beads.")))

    def test_uncertainty_scope_is_lost_between_text_and_the_coarse_claim(self):
        from report_probe import controlled, setup
        hedge, modal = [next(controlled(a, b))[0] for a, b in ((True, False), (False, True))]
        self.assertNotEqual(hedge.text, modal.text)
        self.assertEqual(replace(hedge, text=modal.text), modal)
        with self.assertRaises(ValueError):
            list(setup(replace(hedge, amount=31)))

    def test_raw_votes_do_not_count_an_invalid_pointer_as_abstaining(self):
        from dataclasses import asdict
        from report_probe import controlled, raw_vote
        f = next(controlled(False, True))[0]
        row = dict(text=f.text, proposal=None)
        valid = self.e.supplied(f)
        for vote, expected in [(None, "abstained"), ("other", "delegated"),
                               (replace(valid, owner=valid.speaker), "invalid")]:
            self.reader.classify.return_value = vote
            self.assertEqual(raw_vote(self.reader, row)[0], expected)
        self.reader.classify.return_value = valid
        with self.assertRaises(ValueError):
            raw_vote(self.reader, row)
        row.update(proposal=asdict(f), exact=True)
        self.assertEqual(raw_vote(self.reader, row)[0], "exact")

    def test_generated_targets_round_trip_without_a_checkpoint(self):
        from train_edits import additions, CLASSES
        from owned import Reading, interpret
        for t, y in additions(30).items():
            text = " ".join(w.capitalize() if c else w for w, c in zip(t.tokens, t.capitals))
            claim = interpret(t, Reading(*CLASSES[y[0]], *(i if i >= 0 else -1 for i in y[1:])), text)
            self.assertIsNotNone(claim)
            self.assertEqual((claim.name, claim.unit), ("ziv", "pebs"))


@unittest.skipUnless(find_spec("torch") and all(
    (ROOT/"results"/"edit-readers"/f"{arm}-{seed}.pt").is_file()
    for arm in ("contrast", "marginal") for seed in (11, 23, 47)), "requires local edit checkpoints")
class LiveTests(unittest.TestCase):
    def test_registered_fits_correct_only_the_right_owner(self):
        from train_edits import register
        from reader_registry import Registry
        from dialogue import Chat
        for endpoint in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        for arm in ("contrast", "marginal"):
            r = Registry()
            register(r, ROOT/"results", default=arm)
            chat = Chat(concepts=True, registry=r)
            for i in (0, 1, 2, 7, 8, 9):
                chat.reply(family()["turns"][i])
                if i in (7, 8, 9):
                    decision = chat.concepts.instances.last
                    self.assertEqual(decision.value, {7: 9, 8: 8, 9: None}[i])
                    self.assertEqual(decision.status, "unknown" if i == 9 else "answer")
            self.assertFalse(chat.concepts.records)
