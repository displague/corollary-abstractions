"""Opening acknowledgments and recorded results, without model checkpoints."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.owner_replay import opening


class Responses(unittest.TestCase):
    def test_strict_reference_format(self):
        self.assertIsNone(opening.decode(" SKIP\n", False))
        self.assertEqual(opening.decode("LIMIT 123456789012", False), ("limit", 123456789012))
        self.assertEqual(opening.decode("NOW 0", False), ("now", 0))
        for text in ("", "now 1", "NOW -2", "LIMIT  7", "NOW １", "LIMIT 1234567890123",
                     "I counted 2.\nNOW 2", "NOW 7\nSKIP", "SKIP 3"):
            self.assertEqual(opening.decode(text, False), opening.INVALID, text)
        for cut in (True, None):
            self.assertEqual(opening.decode("SKIP", cut), opening.INVALID)

    def test_precision_counts_every_issued_number_and_no_malformed_declines(self):
        limit, now = ("limit", 7), ("now", 7)
        outputs = [dict(action=a, spoken=str(a), ns=None) for a in
                   (limit, now, ("limit", 8), None, limit, now, None, opening.INVALID)]
        score = opening.evaluate(outputs, [limit]*4 + [None]*4)
        self.assertEqual(score["codes"], ["correct", "wrong_property", "wrong_number", "miss",
                                          "false_positive", "false_positive", "skip", "invalid"])
        self.assertEqual((score["actions"], score["precision"], score["recall"]), (5, 1/5, 1/4))
        with self.assertRaises(ValueError):
            opening.evaluate(outputs, [limit])

    def test_display_explanation_and_reset_in_chat(self):
        self.enterContext(patch.object(sys, "path", [str(opening.prior.RESULTS.parent), *sys.path]))
        from dialogue import Chat

        text = "Tara's lufel holds 12 pins."
        for kind, phrase in (("limit", "the maximum"), ("now", "the current count")):
            reader = opening.support.Reader(SimpleNamespace(freq={}, classify=lambda _: kind))
            def factory():
                return Chat(candidate=opening.Opening(reader, endorsed=lambda _: True),
                            weights=Path(__file__).with_name("no-weights")/"absent.pt")

            chat = factory()
            out = opening.check_line(chat, text)
            self.assertEqual(out["action"], (kind, 12))
            self.assertEqual(out["spoken"], f"I read 12 as {phrase}.")
            self.assertFalse(out["premature"])
            self.assertEqual(chat.reply("Why?"), f"I used your words, “{text}”")
            self.assertIsNone(opening.check_line(chat, "6 * 9")["action"])
            self.assertEqual(len(chat.candidate.lines), 1)
            opening.check_line(chat, text)
            opening.in_chat.reset(chat)
            self.assertIsNone(chat.candidate.ack)
            self.assertNotIn(text, chat.reply("Why?"))
            self.assertTrue(opening.once(factory, text)["quoted"])

    def test_only_endorsed_single_counts_are_acknowledged(self):
        reader = opening.support.Reader(SimpleNamespace(freq={}, classify=lambda _: "limit"))
        for verdict in (False, None, 1):
            candidate = opening.Opening(reader, endorsed=lambda _: verdict)
            self.assertIsNone(candidate.reply("There are 7 jars."))
            self.assertIsNone(candidate.ack)
        candidate = opening.Opening(reader)
        for text in ("No count.", "There are 3 or 4 jars.", "The maximum is -3."):
            candidate.reply("The limit is 7.")
            self.assertIsNone(candidate.reply(text))
            self.assertIsNone(candidate.ack)


def result(name):
    return json.loads((opening.prior.RESULTS/(name+".json")).read_bytes())


class Evidence(unittest.TestCase):
    def test_mixed_roster_and_silent_control(self):
        prompts = opening.held("blind", opening.INPUTS)
        keys = opening.held("keys", opening.KEYS)
        self.assertEqual(Counter(r["label"] for r in keys), dict(limit=16, now=16, skip=48))
        self.assertTrue(all((r["value"] is None) == (r["label"] == "skip") for r in keys))
        seen = []

        def silent(text):
            seen.append(text)
            return dict(action=None, spoken="", ns=None)

        control = opening.mixed(silent)
        self.assertEqual(seen, [r["text"] for r in prompts])
        self.assertEqual(control["counts"], dict(miss=32, skip=48))
        self.assertIsNone(control["precision"])
        self.assertEqual(control["recall"], 0)
        chat, reference = result("opening_chat"), result("opening_reference")
        for run in (chat, reference):
            self.assertEqual((run["inputs"], run["keys"]), (opening.INPUTS, opening.KEYS))
        self.assertEqual(reference["prompt"], opening.PROMPT)
        self.assertEqual(chat["methods"]["default"]["mixed"]["codes"], control["codes"])
        expected = dict(default=(0, 0, 0), accept=(28, 40, 4), words=(24, 12, 3),
                        panel=(5, 4, 4), agree=(5, 1, 3), reference=(23, 25, 9))
        methods = dict(chat["methods"], reference=reference)
        self.assertEqual(set(methods), set(expected))
        for name, record in methods.items():
            row = record["mixed"]
            correct, false, wrong = expected[name]
            counts = Counter(row["codes"])
            self.assertEqual(row["counts"], counts)
            self.assertEqual((row["total"], row["positives"], len(row["codes"])), (80, 32, 80))
            self.assertEqual((counts["correct"], counts["false_positive"], counts["wrong_property"]),
                             expected[name], name)
            self.assertEqual(row["actions"], correct+false+wrong)
            self.assertEqual(row["recall"], correct/32)
            self.assertEqual(row["precision"], correct/row["actions"] if row["actions"] else None)
            self.assertEqual(counts["invalid"], int(name == "reference"))
            if name != "reference":
                self.assertEqual(row["quotes"], row["actions"])
        # Even agreement quoted an unendorsed report and confused counts with limits.
        codes = methods["agree"]["mixed"]["codes"]
        self.assertEqual([r["id"] for r, code in zip(prompts, codes) if code == "false_positive"], [74])
        self.assertEqual([r["id"] for r, code in zip(prompts, codes) if code == "wrong_property"], [13, 19, 65])

    def test_paired_errors_and_retained_final_answers_and_sources(self):
        reserve = result("reserve_chat")["methods"]
        methods = result("opening_chat")["methods"]
        both = dict(accept=(24, 24), words=(7, 1), panel=(0, 0), agree=(0, 0))
        for name, expected in both.items():
            for cohort, count in zip(("detour", "assent"), expected):
                record = methods[name][cohort]
                changed = record["changed"]
                self.assertEqual((record["turns"], changed["total"], changed["positives"]), (208, 48, 24))
                issued = [code in ("correct", "wrong_property", "wrong_number", "false_positive")
                          for code in changed["codes"]]
                self.assertEqual(sum(a and b for a, b in zip(issued[::2], issued[1::2])), count)
                final, old = record["final"], reserve[name][cohort]
                for field in ("digest", "total", "groups", "visible", "codes", "direct", "excluded"):
                    self.assertEqual(final[field], old[field], (name, cohort, field))
                self.assertEqual(final["setup_digits"], record["offered"])
                self.assertEqual(final["setup_fallbacks"]+record["offered"], old["setup_fallbacks"])

    def test_public_requests_and_scripts(self):
        methods = result("opening_public")["methods"]
        self.assertEqual(set(methods), {"accept", "agree", "words", "panel"})
        for run in methods.values():
            self.assertEqual((run["overall"]["total"], run["overall"]["changed"]), (1750, 0))
            for task in run["tasks"].values():
                self.assertEqual(task["candidate"]["outputs_sha256"], task["default"]["outputs_sha256"])
            scripts = run["scripts"]
            self.assertEqual((scripts["total"], scripts["lost"], scripts["gained"]), (16, [], []))
            self.assertGreater(scripts["changed_turns"], 0)

    def test_interruptions_and_implicit_correction_failure(self):
        methods = result("opening_interruptions")["methods"]
        self.assertEqual(set(methods), {"accept", "agree", "words", "panel"})
        for name, probes in methods.items():
            self.assertEqual(probes["handled"]["replies"], ["54"])
            for key in ("plain", "handled", "implicit"):
                row = probes[key]
                self.assertEqual(row["value"], 12)
                self.assertIn("“Tara's lufel holds 12 pins.”", row["explanation"])
            self.assertEqual(probes["handled"]["after"], 2)
            self.assertEqual(probes["implicit"]["replies"] == ["I read 18 as the current count."],
                             name in ("accept", "words"))
            self.assertEqual(probes["explicit"]["value"], "conflict")
            self.assertIn("“Actually, Tara's lufel holds 18 pins.”", probes["explicit"]["explanation"])
            reset = probes["reset"]
            self.assertEqual((reset["before"], reset["after"], reset["value"]), (2, 0, None))
            self.assertNotIn("Tara", reset["explanation"])
