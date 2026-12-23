"""Exercise the three supplied decisions without checkpoints or private captures."""
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "offline Chat imports Torch")
class PlanInterventionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(HERE), *sys.path]):
            import plan_intervention as trial
        cls.trial = trial
        cls.histories = trial.plan_reference.schedule(HERE)
        cls.keys = trial.capture.pinned(HERE/"plans_keys.json", trial.KEYS)

    def case(self, i, turns=None):
        lines = self.histories[i]
        return self.trial.case(lines, self.keys[i],
                               dict(input=self.trial.probe.capture.digest(lines), turns=turns or [{}, {}, {}]))

    def test_direct_program_and_distinct_literal_evidence(self):
        cases = [self.case(i) for i in range(48, 64) if self.keys[i]["kind"] in self.trial.PEOPLE]
        self.assertEqual(len(cases), 8)
        for c in cases:
            self.assertEqual({(s.turn, s.slot) for s in c.shares.values()}, {(2, 0), (2, 1)})
            for who, s in c.shares.items():
                self.assertEqual(c.problem.compute(s.amount)[0] == c.answer, who == c.owner)
        with self.assertRaises(ValueError):
            self.case(50)  # edit, outside the personal subset
        with self.assertRaisesRegex(ValueError, "Different frozen history"):
            self.trial.case(self.histories[48], self.keys[48], dict(input="changed", turns=[]))

    def setUp(self):
        # Keep the actual plan, share and question handlers. A reader that
        # always declines makes every supplied factor independently necessary.
        chat = self.trial.chat
        self.policy = chat.Policy(original=None, decide=None, protect_new=False,
                                  opening=lambda text: chat.model.NONE,
                                  panel=lambda seq: chat.prior.Decision("unclear"))
        session = self.session = SimpleNamespace(policy=self.policy, local=False,
                                                 scale=SimpleNamespace(assist=False))

        def reply(raw):
            session.path = {}
            if raw == "reset":
                original = SimpleNamespace(problem=None, share=None, source="", output="",
                                           reply=lambda *args, **kwargs: None)
                session.problems = chat.Problems(original, session)
                return
            session.problems.turn += 1
            answer, session.basis = session.problems.reply(raw) or ("unsolved", "")
            return answer

        session.reply = reply
        self.cases = []
        for i in (48, 49):
            session.reply("reset")
            turns = [self.trial.probe.observe(session, line) for line in self.histories[i]]
            self.cases.append(self.case(i, turns))
        cleared = patch.object(self.trial.probe.capture.suite, "cleared", return_value=True)
        cleared.start()
        self.addCleanup(cleared.stop)

    def test_factorial_keeps_live_handover_and_resets_policy(self):
        arms = self.trial.evaluate(self.session, self.cases)
        self.assertEqual(len(arms), 9)
        self.assertIs(self.session.policy, self.policy)
        self.assertEqual(arms["shares+question"]["question"], {"skipped": 2})
        self.assertEqual(arms["shares+question"]["prefixes"]["ready"], 0)
        self.assertEqual(arms["opening+shares"]["question"], {"wrong": 2})
        self.assertEqual(arms["opening+question"]["question"], {"right": 2})
        self.assertEqual(arms["opening+question"]["prefixes"]["ready"], 0)
        full = arms["opening+shares+question"]
        self.assertEqual((full["codes"], full["exact"], full["pairs"]), ("++", 2, 1))
        self.assertEqual(full["prefixes"]["allocation"], {"wrong": 1})
        self.assertEqual(arms["reversed"]["codes"], "--")
        self.assertEqual(sum(a["right"] for a in arms.values()), 2)

    def test_replay_rejects_drift_before_and_after_split(self):
        a, b = self.cases
        a.frozen[1]["state"]["focus"] = "user"
        with self.assertRaisesRegex(ValueError, "frozen prefix"):
            self.trial.replay(self.session, a, False, True, True)
        b.frozen[2]["basis"] = "changed"
        with self.assertRaisesRegex(ValueError, "frozen answer"):
            self.trial.replay(self.session, b, False, False, False)

    def test_right_number_with_wrong_literal_address_lacks_proof(self):
        p = self.trial
        rows = [p.replay(self.session, c, True, True, True) for c in self.cases]
        rows[0][-1]["state"]["shares"]["user"]["slot"] = 0
        score = p.summarize(self.cases, rows)
        self.assertEqual((score["right"], score["exact"]), (2, 1))
