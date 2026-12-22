"""Synthetic terminal supervision checks, without external archives or model fits."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    import terminal_data as data


def solution(*steps):
    return "\n".join(f"Compute <<{step}>>." for step in steps) + "\n#### " + steps[-1].split("=")[-1]


class TerminalDataTests(unittest.TestCase):
    def test_terminal_grounding_and_canonical_order(self):
        question = "3 bins, 7 tags and 18 caps."
        for step, expected in (("18+3=21", (0, 0, 2)), ("18-3=15", (1, 2, 0)),
                               ("18*3=54", (2, 0, 2)), ("18/3=6", (3, 2, 0)),
                               ("3-18=-15", (1, 0, 2))):
            with self.subTest(step=step):
                text, chain = data.annotation(question, solution(step))
                self.assertEqual(text, data.parse(question))
                self.assertEqual(chain, (expected,))
        self.assertEqual(data.annotation("55 and 25", "<<55 * 25 = 1375>>\r\n#### 1,375\n")[1],
                         ((2, 0, 1),))

    def test_no_partial_or_invalid_work(self):
        good = solution("18+3=21")
        for work in (good.replace("#### 21", "#### 20"), good + "\n#### 21",
                     good + " dollars", good + ".0", good.replace("#### 21", "#### 2,1"),
                     good.replace("#### ", ""), good.splitlines()[0], "\n#### 21",
                     "<<bad>> " + good, "<<18+3=20>> " + good, "<<" + good,
                     good + ">>", solution("3+18+7=28"), solution("18/7=2"),
                     solution("18/0=0"), solution("18/3=6", "6+7=13", "13-3=10"),
                     solution("18+3=20", "20+7=27"), solution("18-3=15", "15+7=24")):
            with self.subTest(work=work), self.assertRaises(data.Unsupported):
                data.annotation("18 3 7 0", work)

    def test_ambiguous_or_unbound_operands(self):
        for question, work in (("18 and 3 and 3", solution("18-3=15")),
                               ("18 and 3", solution("18+2=20")),
                               ("18 and 3", solution("3*3=9")),
                               ("18 and 3.5", solution("18-3=15")),
                               ("18 and 3 and 9", solution("18-3=15", "15+3=18")),
                               ("18 and 3 and 9", solution("18-3=15", "18+9=27")),
                               ("18 3 15 9", solution("18-3=15", "15+9=24")),
                               ("18 3 9 9", solution("18-3=15", "15+9=24")),
                               ("18 3 9", solution("18-3=15", "15+4=19"))):
            with self.subTest(question=question, work=work), self.assertRaises(data.Unsupported):
                data.annotation(question, work)

    def test_chain_uses_first_result_in_either_position(self):
        for step, expected in (("15-9=6", (1, 4, 0)), ("9-15=-6", (1, 0, 4)),
                               ("15+9=24", (0, 0, 4))):
            text, chain = data.annotation("9 3 2 18", solution("18-3=15", step))
            self.assertEqual(chain, ((1, 3, 1), expected))
            self.assertEqual(len(text.values), 4)

    def test_same_split_with_new_values_and_no_cross_arity_conflicts(self):
        single = ("3 beads and 18 beads", solution("18-3=15"))
        held = ("5 pigments and 35 pigments", solution("35/5=7"))
        chain = ("5 rods, 2 pins and 9 ties", solution("9-5=4", "4*2=8"))
        pairs = [single, held, chain, ("4 BEADS and 20 beads!", solution("20-4=16")),
                 ("4 anchors and 3 anchors", solution("4*3=12")),
                 ("5 3 9", solution("5+3=8")), ("6 4 11", solution("6-4=2", "11-2=9"))]
        excluded = {data.parse("8 anchors and 2 anchors").words}
        train, test, stats = data.partition(pairs, excluded)
        self.assertEqual(train, [(single[0], (1, 1, 0))])
        self.assertEqual(test, [(held[0], (3, 1, 0))])
        self.assertEqual((stats["conflicts"], stats["overlap"]), (1, 1))
        self.assertEqual((stats["single_groups"], stats["two_step_groups"]), (2, 1))
        first, second, audit = data.partition(pairs, excluded, steps=2)
        self.assertEqual(first+second, [(chain[0], ((1, 2, 0), (2, 1, 3)))])
        name = "train" if first else "held"
        self.assertEqual(audit[name]["operations"], [[0, 1, 0, 0], [0, 0, 1, 0]])
        self.assertEqual(audit[name]["reverse"], [[1, 0], [0, 0]])
        other = ("6 rods 3 pins and 10 ties", solution("10-6=4", "4*3=12"))
        changed = data.partition([other], excluded, steps=2)[2][name]
        self.assertEqual(audit[name]["groups_sha256"], changed["groups_sha256"])
        self.assertNotEqual(audit[name]["sha256"], changed["sha256"])

    def test_svamp_projection_requires_digest_and_count_but_no_labels(self):
        raw = json.dumps([{"Body": " 7 bins ", "Question": " 12 tags? "}]).encode()
        digest = sha256(raw).hexdigest()
        with patch.object(Path, "read_bytes", return_value=raw):
            for n, pin in ((2, digest), (1, "changed")):
                with patch.dict(data.public_chat.PINS, SVAMP=("repo", n, pin)):
                    with self.assertRaises(ValueError):
                        data.svamp_words()
            with patch.dict(data.public_chat.PINS, SVAMP=("repo", 1, digest)):
                self.assertEqual(data.svamp_words(), {data.parse("3 bins 5 tags").words})
