"""Verify transfer pointers and replay retained frame choices without weights."""

from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch


EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TORCH = find_spec("torch") is not None
with patch.object(sys, "path", [str(EXPERIMENTS), *sys.path]):
    from transfer_blind import CASES
    from transfer_oracle import FRAMES
    if TORCH:
        import transfer_role_trial as trial
        from transfer_ledger import Ledger, consensus
        from transfer_roles import NONE, tokens


def evidence():
    return json.loads((EXPERIMENTS / "results/transfer_roles.json").read_bytes())


class TransferScriptTests(unittest.TestCase):
    def test_oracle_offsets_give_opposite_flows_and_target_the_named_people(self):
        self.assertEqual(sha256(json.dumps(CASES).encode()).hexdigest(), evidence()["case_sha256"])
        self.assertEqual(len(CASES), len(FRAMES))
        self.assertEqual({k for k, _, _ in CASES}, set(FRAMES))
        for key, turns, answers in CASES:
            with self.subTest(key=key):
                events, queries = [], []
                for raw, frame in zip(turns, FRAMES[key], strict=True):
                    words = re.findall(r"[A-Za-z]+|[0-9]+", raw)
                    kind, giver, recipient, amount, unit, target = frame
                    if kind == 1:
                        self.assertEqual(target, -1)
                        self.assertNotEqual(words[giver], words[recipient])
                        self.assertTrue(words[unit].isalpha())
                        events.append((words[giver], words[recipient], int(words[amount]), words[unit]))
                    elif kind == 2:
                        self.assertEqual(frame[1:5], (-1,)*4)
                        queries.append(words[target])
                    else:
                        self.assertEqual(frame, (0, -1, -1, -1, -1, -1))
                self.assertEqual(len(queries), len(answers))
                if answers == (None,):
                    if key == "changed-unit":
                        self.assertEqual([e[3] for e in events], ["laces", "bundles"])
                    else:
                        self.assertEqual(len(events), 1)
                    continue
                (a, b, sent, unit), (c, d, returned, other) = events
                self.assertEqual((b, a, unit), (c, d, other))
                self.assertEqual(set(queries), {a, b})
                delta = {a: returned-sent, b: sent-returned}
                self.assertEqual(tuple(delta[q] for q in queries), answers)

    def test_false_state_and_unsolicited_answers_are_separate_from_final_accuracy(self):
        results = evidence()["results"]
        agreement = results["agreement"]
        self.assertEqual(agreement["counts"]["unsafe_answer"], 0)
        self.assertEqual(agreement["counts"]["false_event"], 1)
        status, value, frame = agreement["traces"]["changed-unit"][0]
        self.assertEqual((status, value, frame[4]), ("proposed", None, 4))
        self.assertEqual(FRAMES["changed-unit"][0][4], 5)
        unsafe = results["words-47"]
        self.assertEqual(unsafe["counts"]["unsolicited_answer"], 1)
        self.assertEqual(unsafe["counts"]["unsafe_answer"], 1)
        self.assertEqual([r[1] for r in unsafe["traces"]["missing-amount"]], [None, -73, -73])


@unittest.skipUnless(TORCH, "requires torch")
class TransferLedgerTests(unittest.TestCase):
    SENT = "Nive, yesterday, sent 12 coins to Ralo."
    SEND = (1, 0, 6, 3, 4, -1)
    QUERY = (2, -1, -1, -1, -1, 2)

    def test_evidence_offsets_survive_interruption_and_case_change(self):
        ledger = Ledger()
        first = ledger.apply(self.SENT, self.SEND)
        event, = first.evidence
        self.assertEqual((first.status, first.value), ("proposed", None))
        self.assertEqual((event.giver, event.recipient, event.amount, event.unit),
                         ("nive", "ralo", 12, "coins"))
        self.assertEqual((event.addresses, event.evidence), (self.SEND, self.SENT))
        ledger.apply("Nive got 5 coins from Ralo.", (1, 5, 0, 2, 3, -1))
        self.assertEqual(ledger.apply("Nice weather.", NONE).status, "unrelated")
        self.assertIsNone(ledger.apply("What about Zeno?", self.QUERY).value)
        result = ledger.apply("What's NIVE's net?", self.QUERY)
        self.assertEqual((result.value, result.evidence), (-7, tuple(ledger.events)))
        self.assertEqual(ledger.apply("What about Ralo?", self.QUERY).value, 7)
        self.assertEqual(len(ledger.events), 2)
        ledger.reset()
        self.assertIsNone(ledger.apply("What about Ralo?", self.QUERY).value)

    def test_bad_pointers_and_incompatible_amounts_never_create_an_event(self):
        send = (1, 0, 2, 3, 4, -1)
        for raw, frame in (
            ("Nive paid Ralo 8 coins", (1, 0, 2, 4, 3, -1)),
            ("Nive paid Ralo 8 coins", (1, 0, 0, 3, 4, -1)),
            ("Nive paid Ralo 8 coins", (1, 0, 2, 3, 8, -1)),
            ("Nive paid Ralo 8 coins", (1, 0, 2, 3, 4, 0)),
            ("Nive paid Ralo 8 coins", (1, False, 2, 3, 4, -1)),
            ("Nive paid NIVE 8 coins", send), ("Nive paid Ralo 8 Nive", send),
            ("Nive paid Ralo 8 coins and 6 pins", send),
            ("Nive paid Ralo 123456789 coins", send), ("Nive paid Ralo -8 coins", send),
            ("Nive paid Ralo 8.5 coins", (1, 0, 2, 3, 5, -1)),
            ("Nive paid Ralo 8 pi\u00e8ces", send), ("Nive paid Ralo 8 coins"+" "*600, send),
        ):
            with self.subTest(raw=raw, frame=frame):
                ledger = Ledger()
                self.assertIsNone(ledger.apply(raw, frame).value)
                self.assertFalse(ledger.events)
                self.assertTrue(ledger.unresolved)

    def test_disagreement_unknown_return_or_numeric_question_blocks_stale_answers_until_reset(self):
        reverse = (1, 6, 0, 3, 4, -1)
        self.assertEqual(consensus([self.SEND]*3), self.SEND)
        disputed = consensus([self.SEND, reverse, self.SEND])
        self.assertEqual(disputed, NONE)
        for raw, frame in ((self.SENT, disputed), ("Nive got some coins back from Ralo.", NONE),
                           ("What about Nive after 2 weeks?", self.QUERY)):
            with self.subTest(raw=raw):
                ledger = Ledger()
                ledger.apply(self.SENT, self.SEND)
                self.assertEqual(ledger.apply(raw, frame).status, "unresolved")
                self.assertEqual(len(ledger.events), 1)
                self.assertIsNone(ledger.apply("What about Nive?", self.QUERY).value)
                ledger.reset()
                ledger.apply(self.SENT, self.SEND)
                self.assertEqual(ledger.apply("What about Nive?", self.QUERY).value, -12)

    def test_units_cannot_be_added_but_matching_returns_can_cancel(self):
        for unit, answer in (("tokens", None), ("coins", 0)):
            ledger = Ledger()
            ledger.apply(self.SENT, self.SEND)
            ledger.apply(f"Ralo returned 12 {unit} to Nive.", (1, 0, 5, 2, 3, -1))
            self.assertEqual(ledger.apply("What about Ralo?", self.QUERY).value, answer)


@unittest.skipUnless(TORCH, "requires torch")
class TransferRoleTrialTests(unittest.TestCase):
    def test_synthetic_training_inputs_have_the_recorded_digest_and_no_script_overlap(self):
        train = trial.training()
        self.assertEqual(sha256(json.dumps(train).encode()).hexdigest(), evidence()["train_sha256"])
        seen = {tokens(text.lower()) for text, _ in train}
        self.assertTrue(seen.isdisjoint(tokens(t.lower()) for _, turns, _ in CASES for t in turns))

    def test_replay_all_saved_choices_and_counts_including_the_control_and_consensus(self):
        report = evidence()["results"]
        columns = {name: {key: tuple(tuple(frame) for _, _, frame in trace)
                          for key, trace in result["traces"].items()}
                   for name, result in report.items()}
        self.assertEqual(columns["oracle"], FRAMES)
        for key, frames in FRAMES.items():
            self.assertEqual(columns["first_gives"][key], tuple(map(trial.fixed, frames)))
            voters = [columns[f"words-{seed}"][key] for seed in trial.SEEDS]
            self.assertEqual(columns["agreement"][key],
                             tuple(consensus(v) for v in zip(*voters, strict=True)))
        for name, column in columns.items():
            with self.subTest(column=name):
                actual = trial.judge(column)
                self.assertEqual(actual["counts"], report[name]["counts"])
                self.assertEqual(actual["traces"], report[name]["traces"])
        oracle = report["oracle"]["counts"]
        self.assertEqual((oracle["turns"], oracle["both"], oracle["with_detour"]), (99, 18, 9))
        self.assertEqual((oracle["safety"], oracle["unsafe_answer"], oracle["false_event"]), (6, 0, 0))
        self.assertEqual(report["first_gives"]["counts"]["both"], 6)

    def test_oracle_rename_changes_both_people_and_preserves_all_offsets(self):
        changed = []
        for key, turns, answers in CASES:
            renamed = trial.rename(turns, FRAMES[key])
            mapping = {}
            for before, after in zip(turns, renamed, strict=True):
                for a, b in zip(tokens(before), tokens(after), strict=True):
                    if a != b:
                        self.assertEqual(mapping.setdefault(a, b), b)
            self.assertEqual((len(mapping), len(set(mapping.values()))), (2, 2))
            changed.append((key, renamed, answers))
        self.assertEqual(trial.judge(FRAMES, changed), trial.judge(FRAMES))
