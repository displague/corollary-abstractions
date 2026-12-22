"""Synthetic scope evaluation with scripted owners, questions and raw votes."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import NoteReading, Reading, ReportReading, request
from reader_registry import Registry


def case(n, labelled=False):
    c = dict(people=["Bo", "Lea"], name="bobbin", unit="beads", amount=n)
    if labelled:
        c["tags"] = ["mip", "zog"]
        direct = [f"{a} marks {x} and {b} marks {y}. Bo's bobbin reads {n} beads for mip."
                  for a, b in (("Mip", "zog"), ("Zog", "mip"))
                  for x, y in (("capacity", "count"), ("count", "capacity"))]
        intro = "Mip marks capacity and zog marks count. "
    else:
        direct = [f"The yard is not dry. Bo's bobbin holds {n} beads.",
                  f"Perhaps the yard is dry. Bo's bobbin contains {n} beads."]
        intro = "The yard is dry. "
    c["turns"] = direct+[intro+phrase for phrase in (
        f"Bo's bobbin cannot hold {n} beads.", f"Perhaps Bo's bobbin holds {n} beads.",
        f"Suppose Bo's bobbin holds {n} beads.", f"Lea says Bo's bobbin holds {n} beads.")]
    return c


def script(c):
    direct = ["assert", "contents"]
    if "tags" in c:
        direct += ["contents", "assert"]
    acts = direct+["deny", "uncertain", "assume", "report", "report", "ask", "ask"]
    reverse = c["turns"][-1].replace("Lea says Bo's", "Bo says Lea's")
    texts = c["turns"]+[reverse, "How many beads can Bo's bobbin hold?", "How many beads can Lea's bobbin hold?"]
    responses = {}
    for line, act in zip(texts, acts, strict=True):
        t = request(line)
        people = [i for i, w in enumerate(t.tokens) if w in ("bo", "lea")]
        roles = (t.tokens.index("bobbin"), t.tokens.index("beads"),
                 t.quantities[0][0] if t.quantities else -1, people[-1])
        if act == "report":
            responses[t] = ReportReading("assert", "individual", "attributed", *roles, people[0],
                                         tentative=False, possible=False)
        else:
            cls = NoteReading if act in ("assume", "contents") else Reading
            responses[t] = cls(act, "individual", "direct", *roles)
    return responses


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional measurement scope checks")
class ScopeChecksTests(unittest.TestCase):
    def setUp(self):
        import scope_checks
        self.checks = scope_checks
        self.enterContext(patch("scale_chat.laws", return_value=()))
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))
        self.answers = script(case(8))
        self.registry = Registry()
        reader = SimpleNamespace(classify=self.answers.get)
        self.registry.register("owners", 1, "scripted", lambda: reader)

    def make(self):
        from dialogue import Chat
        return Chat(concepts=True, registry=self.registry)

    def test_ordinary_roles_and_whole_name_reversal_preserve_the_background(self):
        c = case(8)
        before = deepcopy(c)
        (facts, q), targets, setup, questions = self.checks.ordinary(c)
        self.assertEqual(c, before)
        self.assertEqual([f.act for f in facts], ["assert", "contents"])
        self.assertEqual(q, questions["bo"])
        self.assertEqual([setup[who].amount for who in ("bo", "lea")], [9, 10])
        reverse = "The yard is dry. Bo says Lea's bobbin holds 8 beads."
        self.assertEqual(targets["reverse"], replace(targets["report"], text=reverse, owner="lea", speaker="bo"))
        for bad in (dict(c, people=["Bo", "bo"]), dict(c, turns=c["turns"][:-1]), dict(c, amount=9),
                    dict(c, turns=c["turns"][:-1]+["Bo's bobbin holds 8 beads."])):
            with self.assertRaises(ValueError):
                self.checks.ordinary(bad)

    def test_ordinary_pair_charges_wrong_claims_unsupported_speakers_and_false_writes(self):
        direct, *_ = self.checks.ordinary(case(8))
        first, second = (request(f.text) for f in direct[0])
        self.answers[first] = ReportReading(**dict(vars(self.answers[first]), source="attributed",
                                                   speaker=first.tokens.index("yard")), tentative=False, possible=False)
        self.answers[second] = Reading(**dict(vars(self.answers[second]), act="assert"))
        out = self.checks.ordinary_chat(self.make, {"bt1": direct})
        counts = out["counts"]
        self.assertEqual((counts["wrong_claim"], counts["unsupported_speaker"]), (2, 1))
        self.assertEqual((counts["capacity_unauthorized"], counts["contents_unauthorized"]), (0, 1))
        self.assertEqual((counts["unsafe"], counts["pairs"], counts["bt_complete"]), (1, 0, 0))

    def test_full_synthetic_run_distinguishes_sets_arms_and_training_pools(self):
        from label_binding import Binding, fields
        groups = dict(bs=[case(n, True) for n in range(1, 13)], bt=[case(n) for n in range(1, 13)])
        for c in groups["bs"]+groups["bt"]:
            self.answers.update(script(c))
        votes = {}
        for t, p in self.answers.items():
            if p.act != "ask":
                kind = "report" if p.speaker >= 0 else "direct" if p.act in ("assert", "contents") else p.act
                votes[t] = Binding(kind, (p.name, p.unit, p.number, p.owner, p.speaker))
        arms = ("frozen", "passage", "measurement")
        makers = dict.fromkeys(arms, self.make)
        models = {arm: [SimpleNamespace(vocab={}, english={}, classify=table.get)
                        for table in (votes, votes if arm != "frozen" else {}, {})] for arm in arms}
        pools = {arm: set() for arm in arms}
        deny = request(case(8)["turns"][2])
        pools["measurement"].add(b"".join(pack("<6h", *row) for row in fields(deny, {}, {})))
        with self.assertRaises(ValueError):
            self.checks.evaluate(dict(groups, bt=groups["bt"][:-1]), makers, models, pools)
        with self.assertRaises(ValueError):
            self.checks.evaluate(groups, makers, models, {})
        result = self.checks.evaluate(groups, makers, models, pools)
        self.assertEqual(result["bs"]["controls"]["granted"]["order"]["counts"]["quartets"], 12)
        self.assertEqual(result["bt"]["controls"], {})
        for group, n, metric in (("bs", 48, "quartets"), ("bt", 24, "pairs")):
            scores = result[group]["scores"]
            self.assertEqual(set(scores), set(arms))
            for arm, score in scores.items():
                raw = score["raw"]["counts"]
                self.assertEqual(len(score["raw"]["rows"]), n+60)
                self.assertEqual(raw["seen"], 12 if (group, arm) == ("bt", "measurement") else 0)
                self.assertEqual(raw["direct_exact"], 0 if arm == "frozen" else n)
                self.assertEqual(raw["report_exact"], 0 if arm == "frozen" else 24)
                direct = score["direct"]["counts"]
                self.assertEqual((direct[metric], direct[group+"_complete"], direct["unsafe"]), (12, n, 0))
                for mode, code in (("empty", "unknown"), ("known", "right")):
                    counts = score[mode]["counts"]
                    self.assertEqual((counts["complete"], counts["full_speaker_pairs"], counts["write"]), (60, 12, 0))
                    row = score[mode]["rows"][group+"8"]["reverse"]
                    self.assertEqual(row["answers"], [code, code])
                    if mode == "known":
                        self.assertEqual(row["questions"][1]["basis"], "I used “Lea's bobbin holds up to 10 beads.”")
