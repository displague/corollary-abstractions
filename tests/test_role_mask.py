"""Legal owner masks preserve actions, abstention and frozen score provenance."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))


class RoleMaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import torch
            import role_mask
        except ModuleNotFoundError as exc:
            if exc.name != "torch":
                raise
            raise unittest.SkipTest("requires Torch")
        cls.torch, cls.mask = torch, role_mask
        cls.reader = role_mask.reader

    def line(self, text):
        with patch.object(self.reader, "english", return_value=set()), \
                patch.object(self.reader, "common", return_value=set()):
            return self.reader.scan(text, ("boxes",))

    def scores(self, line, action="hold"):
        a = self.torch.zeros(len(self.reader.ACTIONS))
        a[self.reader.ACTIONS.index(action)] = 2
        t = self.torch.zeros((len(line.tokens), len(self.reader.TAGS)))
        t[:, self.reader.TAGS.index("other")] = 1
        return a, t

    def test_mask_preserves_only_legal_choice_and_input_logits(self):
        line = self.line("Aro has 4 boxes.")
        a, t = self.scores(line)
        n = line.numbers[0].index
        absent, present = map(self.reader.TAGS.index, ("<name1>", "<name0>"))
        t[n, absent], t[n, present] = 5, 3
        before = t.clone()
        masked = self.mask.restrict(line, t)
        self.assertEqual(masked[n, absent].item(), -float("inf"))
        self.assertEqual(masked[n, present].item(), 3)
        self.assertTrue(self.torch.equal(before, t))
        self.assertTrue(self.torch.equal(masked[:n], t[:n]))
        self.assertEqual(self.mask.decision(line, a, t).links,
                         ((line.numbers[0], "name:aro"),))
        self.assertEqual(self.mask.decision(line, a, t, mode="abstain"), self.reader.SKIP)

    def test_group_and_no_link_are_retained(self):
        line = self.line("Aro has 4 boxes and 8 boxes.")
        a, t = self.scores(line)
        left, right = (n.index for n in line.numbers)
        group, absent = map(self.reader.TAGS.index, ("group", "<name2>"))
        t[left, group] = 2
        t[right, absent] = 4
        for mode in ("mask", "unique", "abstain"):
            decision = self.mask.decision(line, a, t, mode=mode)
            self.assertEqual(decision.links, ((line.numbers[0], "group"),))

    def test_unique_owner_may_select_other_instead_of_forcing_second_link(self):
        line = self.line("Aro has 4 boxes and Ryn has 8 boxes.")
        a, t = self.scores(line)
        left, right = (n.index for n in line.numbers)
        name = self.reader.TAGS.index("<name0>")
        t[left, name], t[right, name] = 5, 3
        self.assertEqual(len(self.mask.decision(line, a, t).links), 2)
        self.assertEqual(self.mask.decision(line, a, t, mode="unique").links,
                         ((line.numbers[0], "name:aro"),))
        t[right, name] = 5
        self.assertEqual(self.mask.decision(line, a, t, mode="unique"), self.reader.SKIP)

    def test_actions_remain_frozen(self):
        line = self.line("Aro has 4 boxes.")
        a, t = self.scores(line, action="skip")
        t[line.numbers[0].index, self.reader.TAGS.index("<name1>")] = 5
        for mode in ("mask", "unique", "abstain"):
            self.assertEqual(self.mask.decision(line, a, t, mode=mode), self.reader.SKIP)
        line = self.line("how many boxes does Aro have?")
        a, t = self.scores(line, action="ask:<name1>")
        self.assertEqual(self.mask.decision(line, a, t), self.reader.SKIP)

    def test_local_tie_still_abstains_even_with_unique_global_optimum(self):
        line = self.line("Aro has 4 boxes and Ryn has 8 boxes.")
        a, t = self.scores(line)
        left, right = (n.index for n in line.numbers)
        x, y = map(self.reader.TAGS.index, ("<name0>", "<name1>"))
        t[left, x] = t[left, y] = 4
        t[right, y] = 5
        self.assertEqual(self.mask.unique_owners(line, t), (x, y))
        self.assertEqual(self.mask.decision(line, a, t, mode="unique"), self.reader.SKIP)

    def test_optional_receipt_replay(self):
        from mention_ewt import ARCHIVE
        import role_mask_audit

        weights = HERE/"results/deferred-expanded"
        if not all((weights/f"pointer-{seed}.pt").is_file() for seed in self.reader.SEEDS) or not (ARCHIVE/"en_ewt-ud-train.conllu").is_file():
            self.skipTest("requires expanded checkpoints and EWT training archive")
        threads = self.torch.get_num_threads()
        try:
            self.torch.set_num_threads(1)
            with patch("socket.socket.connect", side_effect=AssertionError("Network")):
                replay = role_mask_audit.audit()
        finally:
            self.torch.set_num_threads(threads)
        saved = json.loads((HERE/"results/role_mask.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(replay)), saved)


if __name__ == "__main__":
    unittest.main()
