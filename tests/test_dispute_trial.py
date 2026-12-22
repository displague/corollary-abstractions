"""Check conclusions on a controlled family before scoring any fresh material."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


def example(tentative):
    a, b = ("thinks", "might") if tentative else ("says", "can")
    turns = ["Amy's vidlet holds 5 beads.", "Bo's vidlet holds 8 beads.",
             "Amy's vidlet holds 9 beads.", "Actually Amy's vidlet holds 9 beads.",
             "Amy's vidlet cannot hold 9 beads.", "Amy's vidlet might hold 9 beads.",
             f"Bo {a} Amy's vidlet {b} hold 9 beads.", f"Bo's vidlet {b} hold 9 beads, Amy {a}.",
             "Actually Amy's vidlet holds 12 beads.", "How many beads fit in Amy's vidlet?",
             "How many beads fit in Bo's vidlet?", "How many beads fit in a vidlet?",
             "Actually Amy's vidlet holds 5 beads."]
    return dict(name="vidlet", unit="beads", people=["Amy", "Bo"], limits=[5, 8, 9, 12], turns=turns)


@unittest.skipUnless(find_spec("torch"), "optional dispute scoring")
class DisputeScoring(unittest.TestCase):
    def test_supplied_disputes_and_both_resolutions(self):
        from dispute_trial import BRANCHES, RESOLUTIONS, Provided, evaluate_cases, factory, totals
        model = Provided()
        groups = {key: [example(key == "ao")] for key in ("an", "ao")}
        scores, _ = evaluate_cases(factory({}, model), model, groups, True)
        self.assertEqual(totals(scores, BRANCHES)["complete"], 12)
        self.assertEqual(totals(scores, RESOLUTIONS)["complete"], 4)
        for group in scores.values():
            self.assertEqual(group["counts"], dict(families=1, pairs=1))
            for key in RESOLUTIONS:
                self.assertEqual(group["rows"][0][key]["outcomes"],
                                 ["right", "unknown", "clarify", "right", "unknown", "right"])

    def test_reinstatement_needs_new_evidence(self):
        from dispute_trial import Provided, events, factory, question, send
        targets = events(example(False), (False, False))
        model = Provided()
        chat = factory({}, model)()
        send(chat, model, targets[0])
        row = send(chat, model, targets[9])
        self.assertEqual(question(row, targets[12], targets[0], targets[2]), "wrong_evidence")
        self.assertEqual(question(row, targets[8], targets[0], targets[2]), "stale")
        self.assertEqual(question(row, targets[0], targets[0], targets[2]), "right")
        row["basis"] = ""
        self.assertEqual(question(row, targets[0], targets[0], targets[2]), "wrong_evidence")
