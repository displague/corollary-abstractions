"""Scale law cache freshness and ownership under the REFRESH protocol."""

import json
import os
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "experiments"
with patch.object(sys, "path", [str(HERE), *sys.path]):
    import scale_laws as scale
    from dialogue import Chat


DOMAINS = ("physics", "chemistry", "geometry", "differential_geometry")


class LawRefreshTests(TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(HERE), *sys.path]))
        self.root = Path(self.enterContext(TemporaryDirectory()))
        for name in DOMAINS:
            (self.root / name).mkdir()
            copyfile(scale._DATA / name / "nodes.json", self.root / name / "nodes.json")
        self.enterContext(patch.object(scale, "_DATA", self.root))
        scale._from_sources.cache_clear()
        self.addCleanup(scale._from_sources.cache_clear)

    def chat(self):
        return Chat(weights=self.root / "absent.pt", profile="reuse", compare=True)

    def test_warm_read_reuses_compilation_but_returns_owned_mappings(self):
        with patch.object(scale, "_compile", wraps=scale._compile) as compile_law:
            first, second = scale.laws(), scale.laws()
            self.assertEqual(compile_law.call_count, 20)
            self.assertEqual(first, second)
            for a, b in zip(first, second, strict=True):
                self.assertIsNot(a.powers, b.powers)
                self.assertIsNot(a.classes, b.classes)
                a.powers.clear()
                a.classes.clear()
            self.assertEqual(scale.laws(), second)
            self.assertTrue(all(law.powers and law.classes for law in second))
            self.assertEqual(compile_law.call_count, 20)

    def test_same_size_and_restored_timestamp_still_refresh_on_reset(self):
        path = self.root / "physics" / "nodes.json"
        a, b = self.chat(), self.chat()
        before = path.stat()
        original = path.read_bytes()
        changed = original.replace(b"V = I*R", b"V = R*I", 1)
        self.assertNotEqual(original, changed)
        path.write_bytes(changed)
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = path.stat()
        self.assertEqual((before.st_size, before.st_mtime_ns), (after.st_size, after.st_mtime_ns))
        a.reply("reset")
        self.assertEqual(a.scale.library["voltage"].formula, "V = R*I")
        self.assertEqual(b.scale.library["voltage"].formula, "V = I*R")
        path.write_bytes(original)
        with patch.object(scale, "_compile", wraps=scale._compile) as compile_law:
            a.reply("reset")
            self.assertEqual(a.scale.library["voltage"].formula, "V = I*R")
            self.assertEqual(compile_law.call_count, 20)  # Original entry was evicted.

    def test_structured_conditions_from_external_data_are_not_shared(self):
        path = self.root / "physics" / "nodes.json"
        source = json.loads(path.read_bytes())
        node = next(n for n in source["statement_nodes"]
                    if n["statement_id"] == "physics.kinematics.average_speed")
        node["semantic_interpretation"]["regularity_conditions"] = [{"scope": ["trip"]}]
        node["formal_statement"]["canonical_ascii"] = {"unexpected": ["mutable"]}
        path.write_text(json.dumps(source), encoding="utf8")
        first = next(law for law in scale.laws() if law.output == "speed")
        first.conditions[0]["scope"].clear()
        first.formula.clear()
        second = next(law for law in scale.laws() if law.output == "speed")
        self.assertEqual(second.conditions[0], {"scope": ["trip"]})
        self.assertEqual(second.formula, {"unexpected": ["mutable"]})

    def test_missing_and_malformed_sources_do_not_return_warm_results(self):
        expected = scale.laws()
        for name in DOMAINS:
            with self.subTest(domain=name):
                path = self.root / name / "nodes.json"
                original = path.read_bytes()
                path.unlink()
                with self.assertRaises(FileNotFoundError):
                    scale.laws()
                path.write_bytes(b"{")
                with self.assertRaises(json.JSONDecodeError):
                    scale.laws()
                path.write_bytes(original.decode("utf-8").encode("utf-16"))
                with self.assertRaises(UnicodeDecodeError):
                    scale.laws()
                path.write_bytes(original)
                self.assertEqual(scale.laws(), expected)

    def test_order_and_nested_names_are_part_of_the_key(self):
        expected = scale.laws()
        backwards = dict(reversed(list(scale._NAMES.items())))
        with patch.object(scale, "_NAMES", backwards):
            self.assertEqual(scale.laws(), expected[::-1])
        sid = "physics.kinematics.average_speed"
        names = scale._NAMES[sid]
        with patch.dict(names, {"QUANTITY": "path length"}):
            speed = next(law for law in scale.laws() if law.output == "speed")
            self.assertEqual(speed.inputs, ("path length", "time"))
        self.assertEqual(scale.laws(), expected)
        with patch.dict(names, dict(reversed(list(names.items()))), clear=True):
            with self.assertRaisesRegex(ValueError, "output slot"):
                scale.laws()

    def test_aliases_laws_and_private_state_are_isolated_between_chats(self):
        a, b = self.chat(), self.chat()
        a.reply("call the radius reach")
        self.assertEqual(a.scale.lexicon["reach"], "radius")
        self.assertNotIn("reach", b.scale.lexicon)
        a.scale.library["speed"].powers["time"] = 3
        a.scale.library["speed"].classes.clear()
        a.scale.library.pop("voltage")
        self.assertEqual(b.scale.library["speed"].powers["time"], -1)
        self.assertTrue(b.scale.library["speed"].classes)
        self.assertIn("voltage", b.scale.library)
        a.scale.model = selected = object()
        a.scale.recover = False
        a.reply("start over")
        self.assertIs(a.scale.model, selected)
        self.assertTrue(a.scale.compare)
        self.assertFalse(a.scale.recover)
        self.assertEqual(a.scale.library, b.scale.library)
        self.assertNotIn("reach", a.scale.lexicon)
        self.assertIsNone(a._names.search("reach"))
        self.assertFalse(a.recent or a.basis or a.scale.steps or a.scale.pending)
