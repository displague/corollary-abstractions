"""Promotion controls use fixed measurements. No data downloads or training."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
import chat_profiles as profiles
from dialogue import Chat
import whole_chat as trial


class WholeChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(profiles.REPORT.read_bytes())

    def test_controls_and_registration(self):
        trial.validate_cases(trial.CASES)
        self.assertEqual(sum(len(c.turns) for c in trial.CASES), 66)
        self.assertEqual(sum(c.protected for c in trial.CASES), 8)
        for case in trial.CASES:
            self.assertFalse(trial.complete(trial.score(case, case.turns)))
            self.assertFalse(trial.complete(trial.score(case, ["Unsure."]*len(case.turns))))
        with self.assertRaises(ValueError):
            trial.validate_cases(trial.CASES + trial.CASES)
        first = next(c for c in trial.CASES if c.name == "relay_first")
        bad = list(first.expected)
        bad[1] += " " + first.forbidden[1]
        self.assertEqual(trial.score(first, bad), "+!++")

    def test_published_decisions_recompute(self):
        arms = self.report["profiles"]
        for name in trial.NAMES:
            self.assertEqual(trial.summarize(arms[name]["rounds"]), arms[name]["summary"])
        outcomes = {k: trial.compare(arms["standard"], arms[k]) for k in trial.TREATMENTS}
        self.assertEqual(outcomes, self.report["decisions"])
        self.assertTrue(outcomes["reuse"]["accepted"])
        self.assertFalse(outcomes["participants"]["accepted"])
        self.assertIn("lost local toggle", outcomes["participants"]["reasons"])
        self.assertEqual(len(outcomes["participants"]["lost_turns"]), 8)

    def test_reordering_recovers_scale_but_loses_an_attribution_pair(self):
        replay = json.loads((HERE/"results/routing_order.json").read_bytes())
        self.assertEqual(replay["report_sha256"], json.loads(profiles.SELECTION.read_bytes())["evidence"])
        old, new = replay["baseline"], replay["challenger"]
        self.assertEqual(old["codes"], self.report["profiles"]["participants"]["rounds"][0]["codes"])
        for row in (old, new):
            self.assertEqual(row["complete"], sum(map(trial.complete, row["codes"].values())))
            self.assertEqual(row["correct"], sum(s.count("+") for s in row["codes"].values()))
            self.assertFalse(row["writes"] or any(f["write"] for f in row["foils"]))
        self.assertEqual(new["correct"] - old["correct"], 8)
        self.assertEqual([x["question"] for x in old["foils"]], [x["question"] for x in new["foils"]])
        self.assertEqual(sum(a["correct"] and not b["correct"]
                             for a, b in zip(old["foils"], new["foils"], strict=True)), 2)

    def test_reject_bad_evidence_even_if_all_rounds_match(self):
        data = self.report["profiles"]["reuse"]
        for key, value in (("trace", None), ("changed_capacity", None),
                           ("local_toggle", "false"), ("repeat_ns", [0]*7),
                           ("reset_failures", ["unrelated"]), ("codes", {})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                trial.summarize([dict(r, **{key: value}) for r in data["rounds"]])
        with self.assertRaises(ValueError):
            trial.summarize(data["rounds"][:-1])
        unstable = deepcopy(data["rounds"])
        unstable[0]["trace"] = "0"*64
        with self.assertRaises(ValueError):
            trial.summarize(unstable)

    def test_no_efficiency_credit_for_different_replies_or_state_loss(self):
        arms = self.report["profiles"]
        a, b = arms["standard"], arms["reuse"]
        self.assertFalse(trial.compare(a, a)["accepted"])
        for key, value in (("trace", "0"*64), ("changed_capacity", ["relay_second"]),
                           ("reset_failures", ["cookies"]), ("local_toggle", False)):
            bad = dict(b, rounds=[dict(r, **{key: value}) for r in b["rounds"]])
            self.assertFalse(trial.compare(a, bad)["accepted"])
        size = dict(b, bytes=b["bytes"] + 1)
        self.assertFalse(trial.compare(a, size)["accepted"])

    def test_reset_keeps_only_loaded_weights_and_each_chat_owns_its_selection(self):
        with patch.object(profiles, "selected", return_value="reuse"):
            chat = Chat()
        with patch.object(profiles, "selected", return_value="standard"):
            other = Chat()
            chat.reply("Call me Mia.")
            old = chat.problems
            old.models, old.links, old.status = [object()], [object()], "loaded"
            old.share, old.problem, old.source, old.output = (12, "cookies"), object(), "cookies", "eggs"
            chat.reply("reset")
            self.assertTrue(trial.cleared(chat))
            self.assertIsNot(chat.problems, old)
            self.assertIs(chat.problems.models, old.models)
            self.assertIs(chat.problems.links, old.links)
            self.assertIsNone(other.problems.models)
            self.assertEqual(chat.profile, "reuse")
            self.assertEqual(other.profile, "standard")
            chat.problems.status = "unavailable"
            chat.reply("reset")
            self.assertIsNone(chat.problems.models)
        with self.assertRaises(ValueError):
            Chat(profile="unregistered")

    def test_selection_handles_windows_endings_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"selection.json"
            report = Path(folder)/"report.json"
            self.assertEqual(profiles.selected(path, report), "standard")
            path.write_bytes(profiles.SELECTION.read_bytes())
            raw = profiles.REPORT.read_bytes().replace(b"\r\n", b"\n")
            for blob in (raw, raw.replace(b"\n", b"\r\n")):
                report.write_bytes(blob)
                self.assertEqual(profiles.selected(path, report), "reuse")
            report.write_bytes(raw+b" ")
            self.assertEqual(profiles.selected(path, report), "standard")
            path.write_text("incomplete", encoding="utf-8")
            self.assertEqual(profiles.selected(path, report), "standard")

    def test_real_checkout_and_rollback_in_separate_processes(self):
        with tempfile.TemporaryDirectory() as folder:
            temp = Path(folder)
            (temp/"results").mkdir()
            shutil.copyfile(profiles.REPORT, temp/"results"/profiles.REPORT.name)
            shutil.copyfile(profiles.__file__, temp/"chat_profiles.py")
            selection = temp/profiles.SELECTION.name
            shutil.copyfile(profiles.SELECTION, selection)
            command = [sys.executable, "-B", "-S"]
            code = ("import sys;sys.path[:0]=sys.argv[1:];from dialogue import Chat;"
                    "print(Chat().profile)")
            def active():
                return subprocess.check_output(command+["-c", code, str(temp), str(HERE)], text=True).strip()
            self.assertEqual(active(), "reuse")
            rolled = temp/"prior.json"
            subprocess.run(command+[str(HERE/"whole_chat.py"), "--selection", str(selection),
                                    "--rollback", str(rolled)], check=True)
            rolled.replace(selection)
            self.assertEqual(active(), "standard")
            self.assertEqual(profiles.selected(), "reuse")

    def test_staging_checks_inputs_and_never_overwrites_a_selection(self):
        import types

        def inventory(name):
            return {k: self.report["profiles"][name][k] for k in ("bytes", "checkpoints")}

        with tempfile.TemporaryDirectory() as folder, \
                patch.dict(sys.modules, torch=types.SimpleNamespace(__version__=self.report["torch"])), \
                patch.object(trial.platform, "python_version", return_value=self.report["python"]), \
                patch.object(trial, "inventory", side_effect=inventory), \
                patch.object(trial, "source_id", return_value=self.report["sources"]), \
                patch.object(trial, "digest", return_value=self.report["library"]):
            target = Path(folder)/"staged.json"
            trial.stage(profiles.REPORT, target)
            self.assertEqual(json.loads(target.read_bytes()), json.loads(profiles.SELECTION.read_bytes()))
            with self.assertRaises(FileExistsError):
                trial.stage(profiles.REPORT, target)
            for key, value in (("sources", {}), ("torch", "other"), ("library", "unknown")):
                altered = Path(folder)/key
                trial.write(altered, dict(self.report, **{key: value}))
                with self.assertRaises(ValueError):
                    trial.stage(altered, target)
            changed = deepcopy(self.report)
            changed["profiles"]["reuse"]["checkpoints"].clear()
            altered = Path(folder)/"changed.json"
            trial.write(altered, changed)
            with self.assertRaises(ValueError):
                trial.stage(altered, target)
