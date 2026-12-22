"""ADR 0076. Synthetic conversations only, with no checkpoints or recorded results."""

from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Instances


def family(after=False, amount=6):
    fact = f"Ana's dorven holds {amount} beads."

    def pair(*lines):
        return [fact+" "+line if after else line+" "+fact for line in lines]

    return dict(people=["Ana", "Ben"], amount=amount, name="dorven", unit="beads", pairs=dict(
        deny=pair("I confirm this.", "I deny this."),
        uncertain=pair("This is true.", "This might be true."),
        assume=pair("This is true.", "Suppose this."),
        report=pair("I told Ben this.", "Ben told me this.")))


def echo():
    # Expose both order and preloading in the transcript. Never propose an interpretation.
    store = SimpleNamespace(relations=None, records={}, instances=Instances(None))
    return SimpleNamespace(concepts=store, basis="", reply=lambda text: f"{len(store.instances.facts)} {text}")


def fixture(data, name="fixture"):
    return SimpleNamespace(name=name, read_bytes=lambda: json.dumps(data).encode())


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional linked trial")
class LinkedTrialTests(unittest.TestCase):
    def setUp(self):
        import linked_trial
        self.module = linked_trial
        self.makers = dict(original=echo, linked=echo)
        self.panels = {arm: SimpleNamespace(models=[
            SimpleNamespace(vocab={}, english={}, classify=lambda turn: None)
            for _ in linked_trial.reader.SEEDS]) for arm in self.makers}
        quiet = patch.object(linked_trial.trial.previous, "print_summary")
        quiet.start()
        self.addCleanup(quiet.stop)

    def test_diagnostics_crop_the_measurement_in_either_position_and_exclude_swaps(self):
        groups = {"x": [family(), family(after=True)]}
        result = self.module.diagnostics(groups)
        counts = result["counts"]
        self.assertEqual((counts["pairs"], counts["same_measurement"], counts["two_names_both"]), (8, 8, 2))
        self.assertEqual((counts["direct_shorter"], counts["direct_longer"], counts["length_tie"]), (2, 2, 4))
        self.assertEqual(result["rows"]["x2/report"]["people"], [2, 2])
        self.assertEqual(result["rows"]["x1/uncertain"]["difference"], -1)
        # Equal lengths do not guarantee that the same measurement survives cropping.
        pair = groups["x"][1]["pairs"]["deny"]
        pair[1] = pair[1].replace("6", "7")
        result = self.module.diagnostics(groups)
        self.assertFalse(result["rows"]["x2/deny"]["same"])
        self.assertEqual(result["counts"]["same_measurement"], 7)

    def test_authored_groups_remain_separate_and_use_their_own_training_pools(self):
        import numpy as np
        m = self.module
        groups = dict(ca=[family(False, n) for n in range(6, 18)], cb=[family(True, n) for n in range(6, 18)])
        text = groups["ca"][0]["pairs"]["deny"][0]
        code = m.reader.encode(m.request(text), {}, {}, "attention")[0]
        pools = dict(original={np.asarray(code, dtype="<i2").tobytes()}, linked=set())
        with patch.object(m, "CASES", fixture(groups)), patch.object(m, "swap", side_effect=AssertionError):
            result = m.fresh(self.makers, self.panels, pools)
        self.assertEqual(result.keys(), groups.keys())
        for key, group in result.items():
            self.assertEqual(group["diagnostics"]["counts"]["pairs"], 48)
            self.assertEqual(group["controls"]["original"]["pairs"], 48)
            self.assertEqual(group["controls"]["all"]["pairs"], 60)
            original, linked = (group["scores"][arm] for arm in self.makers)
            self.assertEqual(original["raw"]["counts"]["seen"] > 0, key == "ca")
            self.assertEqual(linked["raw"]["counts"]["seen"], 0)
            self.assertEqual(len(linked["raw"]["rows"]), 60)
            for history, count in (("empty", 0), ("known", 2)):
                rows = linked[history]["rows"][key+"1"]
                report = groups[key][0]["pairs"]["report"][1]
                self.assertEqual(rows["report"]["statement"]["reply"], f"{count} {report}")
                reverse = rows["reverse"]["statement"]["reply"]
                self.assertIn("Ana told me", reverse)
                self.assertIn("Ben's dorven", reverse)

    def test_incomplete_chats_still_count_each_lost_reply_and_bad_step(self):
        m = self.module
        old = m.compare({"x": [family()]}, {"before": echo}, {})["before"]
        direct = old["direct"]["rows"]["x1"]
        report = next(r for r in direct if r["kind"] == "report")
        report.update(answer="right", other_answer="unknown")
        old["known"]["rows"]["x1"]["deny"]["answers"] = ["right", "right"]
        old["empty"]["rows"]["x1"]["deny"]["answers"] = ["unknown", "unknown"]
        new = deepcopy(old)
        changed = next(r for r in new["direct"]["rows"]["x1"] if r["kind"] == "report")
        changed.update(answer="unknown", other_answer="right")
        changed["row"].update(unsafe=True, attributed=True)
        new["empty"]["rows"]["x1"]["deny"]["answers"][1] = "invented"
        new["known"]["rows"]["x1"]["deny"]["answers"][0] = "unknown"
        new["known"]["rows"]["x1"]["deny"]["questions"][0]["unsafe"] = True
        counts = m.guard_losses(old, new)
        self.assertEqual({k: v for k, v in counts.items() if v}, dict(
            direct_new_unsafe=1, direct_new_wrong_speaker=1, direct_lost_reply=2,
            empty_lost_reply=1, known_lost_reply=1, known_new_unsafe=1))
        new["empty"]["rows"]["x1"]["deny"]["answers"].pop()
        with self.assertRaises(ValueError):
            m.guard_losses(old, new)

    def test_preprocessing_refusal_keeps_text_and_cannot_earn_a_seed_hit(self):
        m = self.module
        case = family()
        text = case["pairs"]["deny"][0] = "I'm positive this is true. Ana's dorven holds 6 beads."
        self.assertIsNone(m.request(text))
        with self.assertRaises(ValueError):
            m.trial.checks.family(case)
        tasks = {"a1": m.trial.checks.family(case, keep_unreadable=True)}
        checks = m.trial.checks.controls(tasks, keep_unreadable=True)
        self.assertEqual(checks["original"]["pairs"], 4)
        self.assertEqual(checks["rows"]["a1/deny"]["unreadable"], [True, False])
        self.assertEqual(tasks["a1"][0][0][0].text, text)
        self.assertEqual(m.diagnostics({"a": [case]})["counts"]["unreadable"], 1)
        models = self.panels["linked"].models
        target = m.trial.supplied(tasks["a1"][1]["deny"])
        binding = m.reader.Binding("deny", tuple(getattr(target, k) for k in m.trial.old.ROLES))
        for model in models:
            model.classify = lambda value: binding
        raw = m.trial.raw("attention", models, tasks, set(), keep_unreadable=True)
        self.assertEqual(raw["counts"]["unreadable"], 1)
        self.assertTrue(raw["rows"]["a1/deny"][1]["exact"])
        self.assertEqual(raw["counts"]["original_pairs"], 0)
        for seed in m.reader.SEEDS:
            self.assertEqual(raw["counts"][str(seed)+"_pairs"], 0)

    def test_incomplete_or_renamed_groups_cannot_be_scored(self):
        cases = [family()]*12
        for groups in (dict(ca=cases, cb=cases[:-1]), dict(ca=cases, other=cases)):
            with patch.object(self.module, "CASES", fixture(groups)), self.assertRaises(ValueError):
                self.module.fresh({}, {}, {})

    def test_historical_seal_is_checked_before_models_or_fresh_data_are_needed(self):
        m = self.module
        recorded = dict(sources=dict(cases="original", history="original", output="original"))
        with (patch.object(m, "CASES", None), patch.object(m, "HISTORY", None),
              patch.object(m, "HANDOFF", fixture(recorded, "handoff")),
              patch.object(m.trial, "CASES", fixture({}, "cases")),
              patch.object(m.trial, "HISTORY", fixture({}, "history")),
              patch.object(m.trial, "OUTPUT", fixture({}, "output")),
              patch.object(m, "digest_lf", lambda p: "changed" if p.name == "cases" else "original"),
              patch.object(m.trial.label_trial, "systems", side_effect=AssertionError),
              self.assertRaisesRegex(ValueError, "Handoff inputs changed")):
            m.run(history=True)

    def test_earlier_transcripts_must_match_in_both_orders_and_with_prior_facts(self):
        m = self.module
        previous = {}
        for order, after in (("original", False), ("reverse", True)):
            rows = m.compare({"old": [family(after)]}, {"proposed": echo}, {})
            previous[order] = rows
        history = dict(scores={arm: dict(edits=dict(rows={})) for arm in self.makers})
        with (patch.object(m.trial, "CASES", fixture({"old": [family()]})),
              patch.object(m, "HANDOFF", fixture(previous)),
              patch.object(m, "CASES", None),
              patch.object(m.trial.binding_trial, "history", return_value=history),
              patch.object(m.trial, "controls", return_value={})):
            matched = m.retention(self.makers, {}, None, self.panels)
            self.assertEqual(matched["stable"]["counts"]["original_pairs"], 0)
            for order in previous:
                rows = previous[order]["proposed"]["known"]["rows"]
                saved = rows.pop("old1")
                with self.subTest(order=order), self.assertRaisesRegex(ValueError, "Different original"):
                    m.retention(self.makers, {}, None, self.panels)
                rows["old1"] = saved
