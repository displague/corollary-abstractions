"""Replay the comparisons without model weights, Rust binaries or accelerator access."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.owner_replay import collect


class RetainedReplay(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "experiments/results/replay_study.json"
        self.data = json.loads(path.read_bytes())
        self.base, self.native, self.runs = (self.data[k] for k in ("standard", "native", "runs"))

    def rebuild(self):
        return collect.report(self.base, self.native, self.runs)

    def test_full_roster_and_original_results(self):
        self.assertEqual([len(self.base), len(self.native), len(self.runs)], [15, 9, 24])
        self.assertEqual({r["sha"] for r in self.runs}, {"e16b41af0f0e2879f4f5b07c3fd006da4e922ad8"})
        self.assertEqual(self.rebuild(), self.data)
        self.assertEqual(self.data["native_calls"], 105852)
        for pop, ref_n, expected in (("household", 133, [26, 12, 26]), ("technical", 182, [0, 0, 8])):
            ref = self.base["reference"]["populations"][pop]
            self.assertEqual(ref["total"]["correct"], ref_n)
            for seed, gained in zip((11, 23, 47), expected):
                name = f"joint-{seed}"
                s = self.base[name]["populations"][pop]
                self.assertEqual((s["total"]["correct"], s["actions"]["pairs"]), (408, 40))
                self.assertEqual((s["total"]["wrong_numbers"], s["total"]["unnecessary_asks"]), (0, 12))
                self.assertEqual(s["replay_passed"], pop == "technical" or seed == 23)
                delta = self.data["against_words"][name][pop]["pairs"]
                self.assertEqual((delta["gained"], delta["lost"]), (gained, 0))
                losses = self.data["against_reference"][name][pop]["turns"]["lost"]
                self.assertEqual(losses, 2 if pop == "technical" and seed != 23 else 0)
                change = self.data["against_joint"][f"ridge-{seed}"][pop]["pairs"]
                self.assertEqual([change["gained"], change["lost"]], [5, 5] if pop == "technical" else [0, 0])

    def test_duplicate_failure_and_mixed_processes(self):
        for replacement in (self.runs[-2], {**self.runs[-1], "exit": 1}, {**self.runs[-1], "sha": "a"*40}):
            with self.assertRaises(ValueError):
                collect.report(self.base, self.native, self.runs[:-1] + [replacement])

    def test_reject_wrong_model_or_protocol(self):
        for run, key, value in ((self.base["reference"]["meta"], "instruction", "Changed"),
                                (self.base["dense-11"], "pins", "0"*64),
                                (self.base["dense-23"]["meta"]["attribute"], "training_pairs", 3500),
                                (self.native["words-11"], "name", "words-23"),
                                (self.native["joint-11"]["meta"], "fallbacks", 1),
                                (self.native["ridge-23"]["meta"], "binary", "1"*64)):
            original = run[key]
            run[key] = value
            with self.assertRaises(ValueError):
                self.rebuild()
            run[key] = original

    def test_only_explicit_timing_fields_can_differ(self):
        pops = self.native["joint-11"]["populations"]
        original = pops["household"]
        altered = pops["household"] = deepcopy(original)
        altered["permutation_seconds"] += 1
        altered["probes_time"]["median_ms"] += 1
        self.rebuild()
        for path, value in ((("trace",), "0"*64), (("outcomes_digest",), "f"*64),
                            (("permutation", "digest"), "a"*64), (("probes", "wrong_numbers"), 1),
                            (("proofs", "probes"), 89), (("proofs", "accepted"), 0),
                            (("probes_time", "extra_metric"), 1),
                            (("changed", "refused"), 1), (("new_time",), 1)):
            row = pops["household"] = deepcopy(original)
            for key in path[:-1]:
                row = row[key]
            row[path[-1]] = value
            with self.assertRaises(ValueError, msg=path):
                self.rebuild()

    def test_observation_logs_round_trip_and_missing_arm(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for group, names in collect.PANEL.items():
                log = "".join(json.dumps(r) + "\n" for r in self.runs if r["name"] in names)
                (folder / (group + ".jsonl")).write_text(log, encoding="utf8")
                for name in names:
                    run = self.base[name] if group == "base" else self.native[name.removeprefix("native-")]
                    (folder / (name + ".json")).write_text(json.dumps(run), encoding="utf8")
            self.assertEqual(collect.collect(folder), self.data)
            (folder / "native.jsonl").write_text("", encoding="utf8")
            with self.assertRaises(ValueError):
                collect.collect(folder)
