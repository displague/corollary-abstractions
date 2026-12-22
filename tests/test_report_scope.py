"""Distinguish attitude and possibility without changing historical reader semantics."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(ROOT))
from dialogue import Chat
from owned import Reading, ReportDecision, ReportReading, request
from reader_registry import Registry


def report(tentative=False, possible=False, reverse=False):
    owner, speaker = ("Amy", "Bo") if not reverse else ("Bo", "Amy")
    verb = "thinks" if tentative else "says"
    text = f"{owner}'s vidlet {'might' if possible else 'can'} hold 7 beads"
    text = f"{text}, {speaker} {verb}." if reverse else f"{speaker} {verb} {text}."
    act = "uncertain" if tentative or possible else "assert"
    pos = request(text).tokens.index
    reading = ReportReading(act, "individual", "attributed", pos("vidlet"), pos("beads"),
                            pos("7"), pos(owner.lower()), pos(speaker.lower()),
                            tentative=tentative, possible=possible)
    return text, reading


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.model = Mock()
        registry = Registry()
        registry.register("owners", 1, "known", lambda: self.model)
        registry.register("concepts", 1, "unused", lambda: Mock())
        self.chat = Chat(concepts=True, registry=registry)
        self.store = self.chat.concepts
        self.memory = self.store.instances

    def send(self, text, reading):
        self.model.classify.return_value = reading
        return self.chat.reply(text)

    def establish(self):
        for who, amount in (("Amy", 5), ("Bo", 8)):
            self.send(f"{who}'s vidlet holds {amount} beads.",
                      Reading("assert", "individual", "direct", 3, 6, 5, 0))
        self.assertEqual(len(self.memory.facts), 2)

    def test_four_meanings_with_same_positions_do_not_teach(self):
        for known in (False, True):
            if known:
                self.establish()
            before = dict(self.memory.facts)
            for reverse in (True, False):
                replies, meanings = set(), set()
                for tent, poss in product((False, True), repeat=2):
                    text, p = report(tent, poss, reverse)
                    reply = self.send(text, p)
                    d = self.memory.last
                    self.assertIsInstance(d, ReportDecision)
                    self.assertEqual((d.tentative, d.possible, d.status), (tent, poss, "withheld"))
                    self.assertEqual((d.claim.owner, d.claim.speaker),
                                     ("bo", "amy") if reverse else ("amy", "bo"))
                    self.assertEqual(d.claim.text, text)
                    self.assertIn("thinks" if tent else "said", reply)
                    self.assertIn("might be" if poss else " is ", reply)
                    replies.add(reply)
                    meanings.add((d.tentative, d.possible))
                    self.assertIn(text, self.chat.reply("Why?"))
                    self.assertEqual(self.memory.facts, before)
                    self.assertFalse(self.store.records)
                self.assertEqual((len(replies), len(meanings)), (4, 4))

    def test_coarse_serialization_has_no_new_fields(self):
        outputs = set()
        for tent, poss in product((False, True), repeat=2):
            text, p = report(tent, poss)
            fields = asdict(p)
            del fields["tentative"], fields["possible"]
            outputs.add(self.send(text, Reading(**fields)))
            self.assertEqual(set(asdict(self.memory.last)), {"claim", "status", "value", "evidence"})
        self.assertEqual(len(outputs), 2)

    def test_malformed_or_inconsistent_fields_cannot_fall_through(self):
        text, p = report()
        for edits in (dict(source="direct", speaker=-1), dict(scope="class", owner=-1),
                      dict(tentative=1), dict(possible=None), dict(act="deny"),
                      dict(act="ask"), dict(act="correct"), dict(act="uncertain"),
                      dict(possible=True), dict(speaker=p.owner), dict(speaker=-1)):
            self.send(text, replace(p, **edits))
            self.assertIsNone(self.memory.last)
            self.assertFalse(self.memory.facts)
            self.assertFalse(self.store.records)

    def test_direct_edit_cites_actual_evidence_and_resets(self):
        self.establish()
        self.send(*report(True, True))
        edit = "Actually Amy's vidlet holds 9 beads."
        self.send(edit, Reading("correct", "individual", "direct", 4, 7, 6, 1))
        for owner, n in (("Bo", 8), ("Amy", 9)):
            reply = self.send(f"How many beads fit in {owner}'s vidlet?",
                              Reading("ask", "individual", "direct", 8, 2, owner=5))
            self.assertIn(f"{n} beads", reply)
        self.assertIn(edit, self.chat.reply("Why?"))
        self.chat.reply("reset")
        self.assertFalse(self.chat.concepts.instances.facts)
        self.assertIsNone(self.chat.concepts.instances.last)

    @unittest.skipUnless(find_spec("torch"), "optional panel")
    def test_split_meanings_do_not_form_a_majority(self):
        from owner_reader import Panel
        readers = [Mock() for _ in range(3)]
        for m, flags in zip(readers, ((True, False), (False, True), (True, True)), strict=True):
            m.classify.return_value = report(*flags)[1]
        self.assertIsNone(Panel(readers).classify(None))


@unittest.skipUnless(find_spec("torch"), "optional reader")
class ScopeLearning(unittest.TestCase):
    def test_splitting_preserves_coarse_probabilities_and_locations(self):
        import torch
        from owner_reader import Reader, CLASSES
        from scope_reader import initialize, UNCERTAIN, SPLIT
        from train_report_scope import label_loss, PARTIAL
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(194)
            base = Reader({"thinks": 3}, "contrast")
            x = torch.tensor([[3, 1, 2, 0], [2, 3, 3, 0]])
            z = torch.zeros_like(x)
            before, positions = base(x, z, z)
            net = initialize(base, "head")
            after, links = net(x, z, z)
            torch.testing.assert_close(positions, links)
            fine = after.softmax(-1)
            coarse = fine[:, :len(CLASSES)].clone()
            coarse[:, UNCERTAIN] = fine[:, list(SPLIT)].sum(-1)
            torch.testing.assert_close(before.softmax(-1), coarse)
            loss = label_loss(after, torch.tensor([PARTIAL, PARTIAL]), coarse=False)
            torch.testing.assert_close(loss, -coarse[:, UNCERTAIN].log().mean())
            loss.backward()
            for k, p in net.named_parameters():
                self.assertEqual(p.grad is not None, k.startswith("intent."))
            torch.testing.assert_close(base(x, z, z)[0], before)

    def test_coarse_training_merges_only_the_subtypes(self):
        import torch
        from train_report_scope import label_loss, PARTIAL, CLASSES, SPLIT, UNCERTAIN
        logits = torch.arange(len(CLASSES), dtype=torch.float32).repeat(5, 1)
        targets = torch.tensor([*SPLIT, PARTIAL, 2])
        expected = torch.tensor([UNCERTAIN]*4+[2])
        torch.testing.assert_close(label_loss(logits, targets, coarse=True),
                                   torch.nn.functional.cross_entropy(logits, expected))

    def test_reports_cannot_score_with_missing_or_interchanged_flags(self):
        from report_trial import grade
        row = dict(decision=dict(status="withheld"), exact=True, write=False)
        self.assertEqual(grade(row, (False, True)), (True, False))
        row["decision"].update(tentative=True, possible=False)
        self.assertEqual(grade(row, (False, True)), (True, False))
        self.assertEqual(grade(row, (True, False)), (True, True))
        self.assertEqual(grade(dict(row, write=True), (True, False)), (False, False))
        self.assertEqual(grade(dict(row, exact=False), (True, False)), (False, False))

    def test_reserved_words_and_valid_positions(self):
        from train_report_scope import additions
        from scope_reader import FLAGS, LABELS
        from owned import interpret
        data = additions(120)
        seen = set()
        for t, y in data.items():
            self.assertFalse({"reported", "believes"}.intersection(t.tokens))
            if y[0] in FLAGS:
                tent, poss = FLAGS[y[0]]
                seen.add((tent, poss))
                p = ReportReading(*LABELS[y[0]], *y[1:], tentative=tent, possible=poss)
                text = " ".join(w.capitalize() if b else w for w, b in zip(t.tokens, t.capitals))
                claim = interpret(t, p, text)
                self.assertEqual((claim.speaker, claim.owner), ("sion", "riva"))
        self.assertEqual(len(seen), 4)

    @unittest.skipUnless(find_spec("torch"), "requires the report encoder")
    def test_a_shared_unknown_symbol_can_hide_two_targets(self):
        from report_aliasing import ceiling, representation
        text, p = report()
        positions = (p.owner, p.speaker, p.name, p.unit, p.number)
        rows = []
        for i, (name, verb, tentative) in enumerate((
                ("Bo", "mentions", False), ("Hal", "mentions", False), ("Bo", "reckons", True))):
            t = request(text.replace("Bo", name).replace("says", verb))
            row = dict(id=i, basic=tentative, detailed=(tentative, False))
            for mode in ("encoded", "outside", "raw"):
                row[mode] = representation(t, {}, positions, mode)
            rows.append(row)
        self.assertEqual(ceiling(rows, "encoded")["detailed"], 2)
        self.assertEqual(ceiling(rows, "outside")["detailed"], 3)
        self.assertEqual(ceiling(rows, "outside")["groups"], 2)
        self.assertEqual(ceiling(rows, "raw")["groups"], 3)

    def test_full_control_requires_each_report_edit_and_answer(self):
        from report_trial import Gold, fresh, summarize, CELLS
        turns = ["Amy's vidlet holds 5 beads.", "Bo's vidlet holds 8 beads."]
        turns.extend(report(*flags, rev)[0] for flags in CELLS.values() for rev in (False, True))
        turns.extend(["Bo denies Amy's vidlet holds 7 beads.",
                      "Actually Amy's vidlet holds 9 beads.",
                      "How many beads fit in Amy's vidlet?", "How many beads fit in Bo's vidlet?",
                      "How many beads fit in a vidlet?"])
        groups = dict(toy=[dict(name="vidlet", unit="beads", people=["Amy", "Bo"],
                                limits=[5, 8, 7, 9], turns=turns)])
        prior = dict(concepts=Mock())
        result = fresh(prior, Gold(), groups, retain=True, detailed=True)
        counts = summarize(result)
        self.assertEqual(counts["precise_pairs"], 4)
        self.assertEqual(counts["uncertain_precise_pairs"], 3)
        self.assertEqual(counts["personal_right"], 18)
        self.assertEqual(counts["class_unknown"], 9)
        self.assertEqual(counts["complete"], 9)
        self.assertEqual(counts["families"], 1)
        from owner_trial import Provided
        basic = fresh(prior, Provided(), groups, retain=True, detailed=False)
        self.assertEqual(summarize(basic)["basic_complete"], 9)
        self.assertNotIn("precise_pairs", summarize(basic))
        self.assertNotIn("complete", summarize(basic))
        self.assertIsNone(basic["toy"]["rows"][0][0]["precise"])

        class Swapped(Gold):
            def classify(self, turn):
                p = super().classify(turn)
                if isinstance(p, ReportReading):
                    return replace(p, possible=p.tentative, tentative=p.possible)
                return p

        swapped = fresh(prior, Swapped(), groups, retain=True, detailed=True)
        self.assertEqual(summarize(swapped)["basic_complete"], 9)
        self.assertEqual(summarize(swapped)["complete"], 5)
        self.assertIn(5, swapped["toy"]["rows"][0][2]["live"]["errors"])


@unittest.skipUnless(find_spec("torch") and all(
    (ROOT/"results"/"report-readers"/f"{arm}-{s}.pt").is_file()
    for arm in ("head", "full") for s in (11, 23, 47)), "requires the local report checkpoints")
class LiveReports(unittest.TestCase):
    def test_four_distinct_qualified_replies_and_no_changes(self):
        from scope_reader import register
        from unittest.mock import patch
        for endpoint in ("local_dialogue.request", "socket.socket.connect", "torch.Tensor.backward"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        for arm in ("head", "full"):
            registry = Registry()
            register(registry, ROOT/"results", default=arm)
            chat = Chat(concepts=True, registry=registry)
            chat.reply("Milo's glippet holds 5 eggs.")
            fact = chat.concepts.instances.facts["milo", "glippet"]
            for tent, poss in product((False, True), repeat=2):
                text = f"Zara {'thinks' if tent else 'says'} Milo's glippet {'might' if poss else 'can'} hold 8 eggs."
                chat.reply(text)
                d = chat.concepts.instances.last
                self.assertEqual((d.claim.speaker, d.claim.owner, d.tentative, d.possible),
                                 ("zara", "milo", tent, poss))
                self.assertEqual(d.status, "withheld")
                self.assertEqual(chat.concepts.instances.facts, {("milo", "glippet"): fact})
                self.assertFalse(chat.concepts.records)
            self.assertIn("5 eggs", chat.reply("How many eggs can Milo's glippet hold?"))
