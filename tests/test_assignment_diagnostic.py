"""Diagnostic accounting distinguishes complete, wrong, partial and unsupported offers."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.append(str(HERE))
try:
    import assignment_diagnostic as audit
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    audit = None


@unittest.skipIf(audit is None, "requires Torch")
class AssignmentDiagnosticTests(unittest.TestCase):
    def test_optional_replay_after_freezing(self):
        from mention_ewt import ARCHIVE
        weights = HERE/"results"
        needed = [ARCHIVE/"en_ewt-ud-train.conllu"]
        for seed in audit.dr.SEEDS:
            needed.extend([weights/"assignments"/f"assignment-{seed}.pt",
                           weights/"deferred-expanded"/f"pointer-{seed}.pt"])
        if not all(p.is_file() for p in needed):
            self.skipTest("requires EWT archive and assignment and expanded checkpoints")
        threads = audit.torch.get_num_threads()
        try:
            audit.torch.set_num_threads(1)
            with patch("socket.socket.connect", side_effect=AssertionError("Network")):
                replay = audit.study()
        finally:
            audit.torch.set_num_threads(threads)
        expected = json.loads((weights/"assignment_diagnostic.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(replay)), expected)

    def test_affirmative_pairs_and_unknown_offers(self):
        forward = (("aro", 4), ("bea", 8))
        reversed_ = (("aro", 8), ("bea", 4))
        keys = [dict(owners=dict(row)) for row in (forward, reversed_)*12]
        keys += [dict(owners={})]*3
        items = [forward, reversed_, forward, forward, (), forward[:1]] + [()]*18
        items += [forward[:1], (), reversed_]
        result = audit.report(items, keys)
        self.assertEqual(result["codes"], "cccwup"+"u"*18+"!.!")
        self.assertEqual((result["exact"], result["wrong"], result["omitted"], result["partial"]),
                         (3, 1, 19, 1))
        self.assertEqual(result["complete"], 1)
        self.assertEqual(result["false_offers"], 2)
        self.assertEqual(result["withheld"], 1)
        self.assertEqual(result["unknown_bad_links"], 3)
        self.assertEqual(result["correct_links"], 6)
        self.assertEqual(result["wrong_links"], 6)
        self.assertEqual(result["false_offer_rows"], [25, 27])

    def test_partial_wrong_owner_is_counted_as_wrong_link(self):
        affirmative = [dict(owners={"aro": 4, "bea": 8})]*24
        result = audit.report([(("aro", 8),)] + [()]*23, affirmative)
        self.assertEqual(result["partial"], 1)
        self.assertEqual(result["wrong"], 0)
        self.assertEqual(result["wrong_links"], 1)

    def test_overlap_and_pair_collisions(self):
        trained = [[[1, 2]], [[3, 4]]]
        gold = [(0, 1), (1, 0)]
        a, b = map(audit.encoded_key, trained)
        encodings = [a, a, b, None] + [None]*20
        targets = [(0, 1), (1, 0), None, None] + [None]*20
        result = audit.overlap(trained, gold, encodings, targets)
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["conflicting"], 1)
        self.assertEqual(result["duplicate_groups"], [[1, 2]])
        self.assertEqual(result["conflicting_groups"], [[1, 2]])
        self.assertIsNone(result["rows"][2]["same_label"])
        self.assertEqual(audit.pair_collisions(encodings), [1])

    def test_nearest_tied_literal_and_nonparticipant(self):
        with (patch.object(audit.dr, "english", return_value=set()),
              patch.object(audit.dr, "common", return_value=set())):
            line = audit.dr.scan("Aro 4 Bea 8 Cee.", ())
        result = audit.controls(line)
        self.assertEqual(result["order"], (("aro", 4), ("bea", 8)))
        self.assertEqual(result["nearest"], ())
        self.assertEqual(audit.controls(None), dict(order=(), nearest=()))

    def test_local_identity_is_not_lexical_meaning(self):
        def view(*words, anonymous=True):
            return audit.preserve_unknowns([words], {"the": 2}, anonymous=anonymous)
        self.assertEqual(view("blue", "red", "red"), view("pale", "dark", "dark"))
        self.assertNotEqual(view("blue", "red", "red"), view("blue", "red", "blue"))
        self.assertEqual(view("won", "the"), view("lost", "the"))
        self.assertNotEqual(view("won", "the", anonymous=False), view("lost", "the", anonymous=False))

    def test_supplied_units_preserve_literal_spans(self):
        with (patch.object(audit.dr, "english", return_value=set()),
              patch.object(audit.dr, "common", return_value=set())):
            line = audit.dr.scan("Aro kept 5 tins, Bea kept one of the 8 tins.", ("tins",))
        subset = audit.linked_literals(line, "tins")
        self.assertEqual(len(line.numbers), 3)
        self.assertEqual(subset.numbers, (line.numbers[0], line.numbers[2]))
        self.assertEqual(subset.words, line.words)
        self.assertEqual(subset.tokens.count("<num>"), 2)


if __name__ == "__main__":
    unittest.main()
