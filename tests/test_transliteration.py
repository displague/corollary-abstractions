#!/usr/bin/env python3
"""The transliteration lane: the two glyph equivalences and what they may move.

ROADMAP-v0.19 item 3a. Three separable claims are checked here, and they are
separable on purpose because each could be true while the others are false:

- **The equivalence is exact.** `≥` is not merely accepted; it produces the
  same token, the same tree and the same canonical skeleton as `>=`. A
  tokenizer that accepted the glyph and built a different relation would parse
  more of the corpus and mean something else by it.
- **The scope is two glyphs.** Every other unicode character the corpus carries
  is still refused. The lane's claim is about an alphabet, and a claim about an
  alphabet made by a change that quietly admitted a grammar would be false.
- **The change is additive at the surface.** `experiments/transliteration_
  served_diff.json` is the artifact rule 3 of the re-freeze discipline owes;
  these tests assert its central claim rather than trusting the file that
  asserts it about itself.

The successor-pin assertions live with the tests that used to read the retired
pin — `test_realization_lexicon`, `test_realize_term`, `test_measure_realization`
and `test_foreign_voice_lexicon` — because the point of re-aiming them was that
the digest keeps a witness in the place a reader already looks for one. What is
checked here is the successor prereg's own internal consistency.

The regeneration test is SLOW (four child interpreters, two of them sweeping
12,777 statements; ~100 s) and is skipped unless `COROLLARY_SLOW_TESTS=1`.
Skipped rather than deleted, and named in the skip message, because "the
artifact regenerates" is the only claim in this file that cannot be checked by
reading the artifact.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import match_signatures as ms  # noqa: E402

PREREG_PATH = ROOT / "experiments" / "transliteration_prereg.json"
RETIRED_PREREG = ROOT / "experiments" / "realization_prereg.json"
DIFF_PATH = ROOT / "experiments" / "transliteration_served_diff.json"
TASKS_PATH = ROOT / "experiments" / "throughput_tasks.json"
PARSER_HOPS = [
    "experiments/exact_literals_prereg.json",
    "experiments/big_op_disclosure_prereg.json",
    "experiments/single_pass_relations_prereg.json",
]

# The served diff records the literal HEAD~1 as well as the parser
# that actually ran. Recreate that relation in a private local checkout.
SERVED_REV = "b1c944043735d5f4ccd5d5198563cc4240588390"
BEFORE_REV = "dfa04f37d52c3c6857ea7d1f734487a24bc46b21"
RATE_REV = "7354188fe134b4c2faae3bbb81be1c48a0db1f97"


def portable_rate(fresh):
    """Check the source before removing the machine-specific checkout prefix."""
    for row in fresh["prereg_revalidated"]["revalidated"]:
        if not row["retirement_hops"]:
            if row["live_pin_source"] != str(PREREG_PATH):
                raise ValueError("unexpected non-retired registration source")
            row["live_pin_source"] = PREREG_PATH.relative_to(ROOT).as_posix()
    return (json.dumps(fresh, indent=2, ensure_ascii=False) + "\n").encode()


def archived_output(revision, writer):
    """Run the registered writer and compare its bytes outside the working tree."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "snapshot"
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "PYTHONPATH"):
            env.pop(key, None)

        def git(*args, cwd=repo):
            return subprocess.check_output(["git", *args], cwd=cwd, env=env)

        git("clone", "--quiet", "--local", "--shared", "--no-checkout",
            str(ROOT), str(repo), cwd=ROOT)
        git("update-ref", "--no-deref", "HEAD", revision)
        expected_parent = BEFORE_REV if revision == SERVED_REV else SERVED_REV
        if git("rev-parse", "HEAD~1").decode().strip() != expected_parent:
            raise ValueError("wrong historical parser pair")
        git("restore", "--source=HEAD", "--worktree", "--", "scripts", "data", "data_holdout", "reports",
            "experiments/realization_prereg.json", "experiments/transliteration_prereg.json",
            "experiments/throughput_tasks.json", "experiments/transliteration_served_diff.json")
        out = repo / "replayed.json"
        subprocess.run([sys.executable, "-B", "scripts/" + writer, "--out", str(out)],
                       cwd=repo, env=env, stdout=subprocess.DEVNULL, check=True)
        return out.read_bytes()

RETIRED_DIGEST = (
    "65fead2f47b6a2cea068cf2ee76db89e6e1bf0fcc7ab57220cdac328be05b599")


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _parse(text: str):
    return ms.canonicalize(ms.Parser(ms.tokenize(text)).parse())


class GlyphEquivalenceTests(unittest.TestCase):
    """`≥` IS `>=`, at the token and everywhere downstream of it."""

    def test_the_glyphs_tokenize_to_the_ascii_relations(self) -> None:
        self.assertEqual(ms.tokenize("a ≥ b"), ["a", ">=", "b"])
        self.assertEqual(ms.tokenize("a ≤ b"), ["a", "<=", "b"])

    def test_the_map_is_exactly_two_rows(self) -> None:
        """The scope limit, asserted rather than described.

        A later commit that adds a third row to `GLYPH_EQUIVALENTS` without a
        new preregistration entry breaks this, which is the intent: the lane's
        floors were frozen against a two-glyph change.
        """
        self.assertEqual(ms.GLYPH_EQUIVALENTS, {"≥": ">=", "≤": "<="})

    def test_the_two_spellings_canonicalize_identically(self) -> None:
        for glyph, ascii_form in ms.GLYPH_EQUIVALENTS.items():
            for template in ("a {} b", "x + 1 {} y * 2", "f(a, b) {} c^2"):
                with self.subTest(glyph=glyph, template=template):
                    self.assertEqual(_parse(template.format(glyph)),
                                     _parse(template.format(ascii_form)))

    def test_the_skeletons_agree_too(self) -> None:
        """Skeleton equality is what the round-trip gate actually compares."""
        self.assertEqual(ms.skeleton(_parse("a ≥ b + 1")),
                         ms.skeleton(_parse("a >= b + 1")))

    def test_the_relation_carried_in_the_tree_is_the_ascii_one(self) -> None:
        """Resolved at the token, so nothing downstream gains a vocabulary row.

        If the tree carried `≥` as its own relation, `RELATIONS`, the
        canonicalizer's symmetric-relation handling and the realization lexicon
        would each need a row, and each of those rows is a place two spellings
        of one relation could drift apart.
        """
        tree = _parse("a ≥ b")
        self.assertEqual(tree[0], "rel")
        self.assertEqual(tree[1], ">=")
        self.assertNotIn("≥", ms.RELATIONS)
        self.assertNotIn("≤", ms.RELATIONS)

    def test_no_other_unicode_is_admitted(self) -> None:
        """Two glyphs, and the ones deliberately left out stay left out."""
        for glyph in ("≠", "∈", "∀", "∃", "√", "∞", "×", "↑", "≡", "⊆"):
            with self.subTest(glyph=glyph):
                with self.assertRaises(ms.TemplateParseError):
                    ms.tokenize(f"a {glyph} b")

    def test_the_ascii_relations_are_untouched(self) -> None:
        """P-E1's ordering rule still holds: `<=` beats a standalone `<`."""
        self.assertEqual(ms.tokenize("a <= b"), ["a", "<=", "b"])
        self.assertEqual(ms.tokenize("a >= b"), ["a", ">=", "b"])
        self.assertEqual(ms.tokenize("a < b"), ["a", "<", "b"])
        self.assertEqual(ms.tokenize("a > b"), ["a", ">", "b"])


class LexiconNeedsNoRowsTests(unittest.TestCase):
    """The finding that made a second dated amendment unnecessary.

    The roadmap's step list anticipated adding `≥` / `≤` rows to
    `data/realization/lexicon.json` and recording another amendment for it.
    Measured instead: the rows are not needed, and — more than that — the
    committed loader REFUSES them. Both halves are asserted, because "not
    needed" and "not admissible" are different facts and only the second one
    closes the question.
    """

    @classmethod
    def setUpClass(cls) -> None:
        import realization_lexicon as rl

        cls.rl = rl
        cls.raw = json.loads(
            (ROOT / "data" / "realization" / "lexicon.json").read_text(
                encoding="utf-8"))

    def test_the_committed_table_has_no_glyph_rows(self) -> None:
        for section in ("relations", "operators", "call_heads", "structural"):
            for key in self.raw[section]:
                self.assertNotIn(key, ("≥", "≤"), section)

    def test_the_ascii_relations_already_carry_the_english(self) -> None:
        self.assertEqual(self.raw["relations"][">="], "is at least")
        self.assertEqual(self.raw["relations"]["<="], "is at most")

    def test_a_glyph_row_sharing_the_phrase_is_refused_forward(self) -> None:
        injured = json.loads(json.dumps(self.raw))
        injured["relations"]["≥"] = "is at least"
        with self.assertRaises(self.rl.LexiconError) as caught:
            self.rl.build(injured)
        self.assertIn("B2", str(caught.exception))

    def test_a_glyph_row_with_its_own_phrase_is_refused_in_reverse(self) -> None:
        """B7: the emitted token must tokenize to itself, and `≥` no longer does.

        This is the deeper reason the alternative is closed. Even a row that
        dodged B2 by inventing a different English phrase would emit the token
        `≥`, which the widened tokenizer now reads back as `>=` — a fluent
        sentence that re-parses to a tree the row did not describe. That is the
        `neg` bug of 2026-08-23 in a new spelling, and the gate added in
        response catches it here without being asked.
        """
        injured = json.loads(json.dumps(self.raw))
        injured["relations"]["≥"] = "is no smaller than"
        with self.assertRaises(self.rl.LexiconError):
            self.rl.build(injured)


class SuccessorPreregTests(unittest.TestCase):
    """The pin the amendment named, and its consistency with what it retired."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        cls.retired = json.loads(RETIRED_PREREG.read_text(encoding="utf-8"))

    def test_the_parser_row_matches_the_tree(self) -> None:
        """Re-aimed 2026-08-24 by `transliteration.prereg.v1.amendment.exact-literals-2026-08-24`.

        This file was the successor pin until ROADMAP-v0.20 §4b retired its
        parser row in turn — two cycles have now touched one file, which is
        exactly the case a single hop gets wrong. The row is checked against
        whatever the declared chain ends at, and the chain must be complete:
        `resolve_pin` raises on a marker naming an amendment this file does
        not record, so a retirement cannot become a way to stop checking.

        Re-aimed again 2026-09-01 by
        `exact_literals.prereg.v1.amendment.big-op-disclosure-2026-09-01`
        (ROADMAP-v0.25 §2, the `sum_total` silent-capture lane), which retired
        the exact-literals parser row into
        experiments/big_op_disclosure_prereg.json. THREE cycles have now
        touched this one file. Only the expected END of the chain moves here;
        the assertion above it — that the chain's terminal pin equals the tree
        — is untouched and is what actually does the checking. Re-aiming
        without an amendment to cite would be a test edited to make a change
        pass, so the amendment is named in this docstring and exists in that
        file's `amendments` array.

        Re-aimed 2026-12-21 UTC by
        `big_op_disclosure.prereg.v1.amendment.single-pass-relations-2026-12-21`.
        The relation renderer lives in the same file. Follow the new hop
        after both earlier ones and still require the live digest to match.
        """
        import prereg_pins

        row = {r["role"]: r for r in self.doc["frozen"]}["parser"]
        self.assertEqual(row["path"], "scripts/match_signatures.py")
        live = prereg_pins.resolve_pin(
            self.doc, row, prereg_path="experiments/transliteration_prereg.json"
        )
        self.assertEqual(_sha256_lf(ROOT / row["path"]), live["sha256_lf"])
        self.assertEqual(live["hops"], PARSER_HOPS)
        self.assertEqual(live["source"], PARSER_HOPS[-1])

    def test_the_relation_renderer_retirement_preserves_the_disclosure_pin(self):
        before, after = [json.loads((ROOT / path).read_text(encoding="utf-8"))
                         for path in PARSER_HOPS[-2:]]
        old, = before["frozen"]
        new, = after["frozen"]
        self.assertEqual(old["sha256_lf"],
                         "77b7a07ac5248a85b1e787887703f2dcdbb9f08eb99bab652b78c61429474869")
        self.assertEqual(new["supersedes"]["sha256_lf"], old["sha256_lf"])
        self.assertNotEqual(new["sha256_lf"], old["sha256_lf"])
        marker = old["retired_for_future_comparisons"]
        self.assertEqual(new["supersedes"]["retired_by"],
                         before["prereg_id"] + ".amendment." + marker["amendment"])
        self.assertEqual(new["recorded"], marker["dated"])

    def test_it_names_the_digest_it_supersedes(self) -> None:
        row = {r["role"]: r for r in self.doc["frozen"]}["parser"]
        self.assertEqual(row["supersedes"]["sha256_lf"], RETIRED_DIGEST)
        self.assertNotEqual(row["sha256_lf"], RETIRED_DIGEST)

    def test_the_retired_prereg_points_here(self) -> None:
        """The chain has to close in both directions or it is not a chain."""
        amendment = self.retired["amendments"][0]
        self.assertEqual(amendment["successor_prereg"]["path"],
                         "experiments/transliteration_prereg.json")

    def test_the_lexicon_pin_agrees_with_the_one_it_re_records(self) -> None:
        here = {r["role"]: r for r in self.doc["frozen"]}["lexicon"]
        there = {r["role"]: r for r in self.retired["frozen"]}["lexicon"]
        self.assertEqual(here["sha256_lf"], there["sha256_lf"],
                         "two preregs pinning one table must pin one digest")

    def test_the_parse_gain_floor_is_frozen_and_has_no_round_trip_floor(
            self) -> None:
        floors = self.doc["frozen_floors"]
        self.assertEqual(floors["parse_gain"]["floor"], 6000)
        self.assertIsNone(floors["round_trip"]["floor"])
        self.assertTrue(floors["round_trip"]["no_floor_is_pre_committed"])

    def test_the_registered_run_row_is_pending_until_it_exists(self) -> None:
        pending = {row["path"]: row for row in self.doc["pending"]}
        script = "scripts/measure_transliteration.py"
        if (ROOT / script).exists():
            frozen = {row["path"]: row for row in self.doc["frozen"]}
            self.assertIn(script, frozen)
            self.assertIn("recorded", frozen[script])
            self.assertNotIn(script, pending)
        else:
            self.assertIn(script, pending)
            self.assertEqual(pending[script]["sha256_lf"], "pending")


class ServedDiffTests(unittest.TestCase):
    """Rule 3's artifact, and the additive-only claim it exists to support."""

    def test_the_historical_comparator_is_still_the_shipped_comparator(self):
        # Verified from SERVED_REV. A different writer needs its own live replay.
        self.assertEqual(_sha256_lf(ROOT / "scripts/transliteration_served_diff.py"),
                         "059a7590a6b91d1d5813d002ec44d9765b0b51c79a9e3e3e43d42fd7b178b556")

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = json.loads(DIFF_PATH.read_text(encoding="utf-8"))
        cls.tasks = json.loads(TASKS_PATH.read_text(encoding="utf-8"))

    def test_it_is_lf(self) -> None:
        self.assertNotIn(b"\r\n", DIFF_PATH.read_bytes())

    def test_nothing_previously_served_changed_or_was_lost(self) -> None:
        """The claim the lane stops on. Zero is the only passing value."""
        self.assertEqual(self.doc["claim"]["changed"], 0)
        self.assertEqual(self.doc["claim"]["lost"], 0)
        self.assertEqual(self.doc["corpus_wide_reading"]["changed"], 0)
        self.assertEqual(self.doc["corpus_wide_reading"]["lost"], 0)
        self.assertTrue(self.doc["claim"]["additive_only"])
        self.assertTrue(self.doc["corpus_wide_reading"]["additive_only"])

    def test_the_corpus_reading_gains_clear_the_frozen_floor(self) -> None:
        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        floor = prereg["frozen_floors"]["parse_gain"]["floor"]
        self.assertGreaterEqual(self.doc["corpus_wide_reading"]["gained"], floor)

    def test_the_two_sides_were_two_different_parsers(self) -> None:
        """Without this, a diff of nothing and a change of nothing look alike.

        The generator's first draft ordered sys.path, which `answer.py:47`
        defeats, and produced a clean diff in which both sides were the NEW
        parser. Every child now reports the parser it loaded and the artifact
        carries all four readings, so the failure mode is visible in the file.
        """
        used = self.doc["mechanism"]["each_child_reports_the_parser_it_loaded"]
        after = self.doc["mechanism"]["after_parser_sha256_lf"]
        self.assertEqual(used["book_before"], RETIRED_DIGEST)
        self.assertEqual(used["corpus_before"], RETIRED_DIGEST)
        self.assertEqual(used["book_after"], after)
        self.assertEqual(used["corpus_after"], after)
        self.assertNotEqual(after, RETIRED_DIGEST)
        # Re-aimed 2026-08-24 by `…amendment.exact-literals-2026-08-24`: the
        # `after` side of THIS diff is the v0.19 transliteration parser, which
        # §4b has since superseded. The artifact records what it compared; the
        # tree has legitimately moved past both of its sides.
        self.assertNotEqual(
            after, _sha256_lf(ROOT / "scripts/match_signatures.py"),
            "this diff's `after` parser is itself retired now; agreeing with "
            "the tree would mean the record moved with it",
        )

    def test_the_witness_gap_is_real_and_the_eleven_are_unmoved(self) -> None:
        """Rule 3's premise, checked instead of quoted.

        `match_signatures.py` is not one of the witnessed modules — that is why
        this artifact is owed. And all eleven that ARE witnessed still match the
        tree, which is what makes the point: the seal is green and the rendered
        output moved anyway.
        """
        witnessed = self.tasks["rendering_module_digests"]
        self.assertNotIn("scripts/match_signatures.py", witnessed)
        self.assertFalse(
            self.doc["the_witness_gap_named_concretely"][
                "match_signatures_is_witnessed"])
        for path, digest in witnessed.items():
            with self.subTest(module=path):
                self.assertEqual(_sha256_lf(ROOT / path), digest)

    def test_the_book_reading_is_reported_even_though_it_is_empty(self) -> None:
        """Zero gains over the book is a result, and it has to be published.

        The book addresses no glyph-carrying statement, so its diff is thirty
        unchanged rows. That is exactly the reading a lane could be tempted to
        leave out; the artifact reports it and says what it does and does not
        establish.
        """
        self.assertEqual(self.doc["claim"]["gained"], 0)
        self.assertEqual(self.doc["claim"]["unchanged"], self.doc["scope"]["count"])
        self.assertTrue(any("ZERO GAINS" in line
                            for line in self.doc["the_book_reading"]))

    @unittest.skipUnless(os.environ.get("COROLLARY_SLOW_TESTS") == "1",
                         "Two historical sweeps require Git history and COROLLARY_SLOW_TESTS=1")
    def test_it_regenerates_identically(self) -> None:
        self.assertEqual(archived_output(SERVED_REV, "transliteration_served_diff.py"),
                         DIFF_PATH.read_bytes().replace(b"\r\n", b"\n"))


def _synthetic_corpus(root: Path, rows: list[tuple[str, str]]) -> Path:
    """A tiny data dir of hand-written statements.

    The committed corpora cannot serve here: every glyph-carrying statement in
    the tree is in `lean_workbook` (12,514 nodes, ~76 s to walk), and no small
    corpus carries a glyph at all. So determinism and the refusal path are
    exercised over statements written for the purpose, which also lets a test
    ASK for a refusal instead of hoping the corpus supplies one.
    """
    target = root / "synthetic"
    target.mkdir(parents=True)
    (target / "nodes.json").write_text(json.dumps({
        "schema": "corollary.corpus.v1",
        "corpus_id": "synthetic",
        "discipline": "synthetic",
        "version": "1",
        "statement_nodes": [
            {"statement_id": sid, "formal_statement": {"canonical_ascii": src}}
            for sid, src in rows
        ],
    }, ensure_ascii=False), encoding="utf-8")
    return root


class RegisteredRunTests(unittest.TestCase):
    """The lane's artifact: its floors, its partition, and its witness."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.path = ROOT / "experiments" / "transliteration_rate.json"
        cls.doc = json.loads(cls.path.read_text(encoding="utf-8"))

    def test_it_is_lf(self) -> None:
        self.assertNotIn(b"\r\n", self.path.read_bytes())

    def test_it_carries_no_wall_clock(self) -> None:
        """A timestamp would make "the registered run" unreproducible."""
        def keys(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    yield key
                    yield from keys(value)
            elif isinstance(node, list):
                for item in node:
                    yield from keys(item)

        found = set(keys(self.doc))
        for forbidden in ("elapsed", "timestamp", "wall_clock", "started_at",
                          "generated_at", "run_at", "duration"):
            self.assertNotIn(forbidden, found)

    def test_it_is_the_run_over_the_committed_corpus(self) -> None:
        self.assertTrue(self.doc["over_the_committed_corpus"]["yes"])

    def test_the_parse_gain_floor_is_met(self) -> None:
        parse = self.doc["parse_rate"]
        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        floor = prereg["frozen_floors"]["parse_gain"]["floor"]
        self.assertEqual(parse["floor"], floor)
        self.assertGreaterEqual(parse["newly_reached"], floor)
        self.assertTrue(parse["floor_met"])

    def test_the_parse_arithmetic_closes(self) -> None:
        parse = self.doc["parse_rate"]
        self.assertEqual(
            parse["under_the_retired_parser"]["parseable"] + parse["newly_reached"],
            parse["parseable"],
        )
        self.assertLessEqual(parse["parseable"], parse["nodes_total"])

    def test_the_retired_parser_count_reproduces_v018(self) -> None:
        """2,172 was v0.18's R0. Recomputed on the same walk, it must agree.

        This is what makes the two artifacts comparable statement for statement
        instead of approximately: if the walk had drifted, the denominators
        would differ and nobody quoting both rates would know.
        """
        historical = json.loads(
            (ROOT / "experiments" / "realization_rate.json").read_text(
                encoding="utf-8"))
        self.assertEqual(
            self.doc["parse_rate"]["under_the_retired_parser"]["parseable"],
            historical["r1"]["denominator"],
        )

    def test_the_round_trip_partition_balances(self) -> None:
        trip = self.doc["round_trip"]
        self.assertTrue(trip["partition_balances"])
        self.assertEqual(trip["served"] + trip["refused"] + trip["failed"],
                         trip["denominator"])
        self.assertEqual(trip["denominator"],
                         self.doc["parse_rate"]["newly_reached"])

    def test_no_round_trip_floor_was_pre_committed(self) -> None:
        """The probe's defining property, asserted in the artifact too."""
        self.assertTrue(self.doc["round_trip"]["no_floor_was_pre_committed"])
        self.assertNotIn("floor_met", self.doc["round_trip"])

    def test_refusals_are_reported_by_class(self) -> None:
        """Not aggregated, even when the count is zero.

        A zero here is a fact about which statements the two glyphs unlock, and
        it stays checkable only if the shape that would hold a non-zero is
        present rather than omitted.
        """
        trip = self.doc["round_trip"]
        self.assertIsInstance(trip["refusals_by_reason"], dict)
        self.assertEqual(sum(trip["refusals_by_reason"].values()),
                         trip["refused"])
        self.assertEqual(len(trip["failures"]), trip["failed"])

    def test_the_cross_check_agrees_with_its_independent_witness(self) -> None:
        cross = self.doc["parse_rate"]["cross_check"]
        self.assertTrue(cross["agrees"])
        self.assertEqual(
            cross["witness_gained"],
            self.doc["parse_rate"]["newly_reached"]
            - self.doc["round_trip"]["refused"]
            - self.doc["round_trip"]["failed"],
        )
        self.assertEqual(
            cross["witness_sha256_lf"],
            _sha256_lf(ROOT / "experiments" / "transliteration_served_diff.json"))

    def test_the_composition_travels_with_the_rate(self) -> None:
        """R1's rule imported: a rate never travels without its denominator."""
        comp = self.doc["newly_reached_composition"]
        self.assertEqual(comp["statements"],
                         self.doc["round_trip"]["denominator"])
        self.assertEqual(sum(row["newly_reached"] for row in comp["per_corpus"]),
                         comp["statements"])
        self.assertEqual(sum(comp["relations_present"].values()),
                         sum(comp["glyph_occurrences"].values()))
        self.assertTrue(comp["reading"])

    def test_it_says_what_the_rate_does_not_establish(self) -> None:
        """A 1.0 over a narrow set must not be readable as corpus coverage."""
        said = self.doc["round_trip"]["what_this_rate_does_and_does_not_establish"]
        self.assertTrue(any("DOES NOT ESTABLISH" in line for line in said))

    def test_it_does_not_blend_with_the_historical_artifact(self) -> None:
        self.assertIn("never blended",
                      self.doc["round_trip"]["not_averaged_with_v018"])

    def test_the_prereg_revalidation_holds_and_names_the_parser(self) -> None:
        """Re-aimed 2026-08-24 by `…amendment.exact-literals-2026-08-24`.

        This artifact is a RECORD OF A MEASUREMENT, not a live gate. It used
        to be checked against the tree, which was right while the tree still
        carried the parser it ran under. ROADMAP-v0.20 §4b moved that parser,
        so asking this artifact to match the tree would be asking a closed
        question — and worse, passing it would mean the record had been
        edited underneath the number it reports.

        What stays checkable is the identity the run declared: the digest it
        names is the one the amendment retired, and it is NOT the tree's.
        """
        gate = self.doc["prereg_revalidated"]
        self.assertEqual(gate["verdict"], "HOLDS")
        used = gate["the_parser_this_run_used"]
        self.assertEqual(used["supersedes"], RETIRED_DIGEST)
        live = _sha256_lf(ROOT / "scripts" / "match_signatures.py")
        self.assertNotEqual(
            used["sha256_lf"], live,
            "the tree has moved past this run's parser; if these agree the "
            "record was edited under the number it reports",
        )
        for row in gate["revalidated"]:
            self.assertTrue(row["agrees"], row["path"])


class RegisteredRunRefusalTests(unittest.TestCase):
    """The writer's own stop conditions, exercised rather than described."""

    @classmethod
    def setUpClass(cls) -> None:
        import measure_transliteration as mt

        cls.mt = mt

    def _refuses(self, prereg: dict) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            injured = Path(tmp) / "prereg.json"
            injured.write_text(json.dumps(prereg), encoding="utf-8")
            with self.assertRaises(self.mt.PreregMismatch) as caught:
                self.mt.revalidate_prereg(injured)
        return str(caught.exception)

    def test_a_drifted_pin_refuses_to_write(self) -> None:
        """Re-aimed 2026-08-24: corrupt a LIVE pin, not a retired one.

        This used to corrupt the `parser` row, which §4b has since retired —
        and a retired row's own digest is deliberately no longer what the
        tree is checked against, so corrupting it now proves nothing. The
        lexicon row carries a live pin and makes the same point.
        """
        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        for row in prereg["frozen"]:
            if row["role"] == "lexicon":
                self.assertNotIn("retired_for_future_comparisons", row)
                row["sha256_lf"] = "0" * 64
        self.assertIn("lexicon.json", self._refuses(prereg))

    def test_retiring_a_pin_is_not_a_way_to_stop_checking_it(self) -> None:
        """The escape hatch this amendment must not have opened.

        A retired row is checked against the SUCCESSOR pin. So corrupting the
        successor must still refuse — otherwise "retired in writing" would be
        a way to launder a file out of every check it was under.

        Rebuilt 2026-09-01 for the third hop
        (`exact_literals.prereg.v1.amendment.big-op-disclosure-2026-09-01`).
        Extended 2026-12-21 UTC for
        `big_op_disclosure.prereg.v1.amendment.single-pass-relations-2026-12-21`.
        Build every declared hop inside the temporary root. Check the
        writer first with the intact chain, then corrupt only its endpoint.
        """
        import prereg_pins
        from unittest.mock import patch

        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        row = {r["role"]: r for r in prereg["frozen"]}["parser"]
        self.assertIn("retired_for_future_comparisons", row)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in PARSER_HOPS + [entry["path"] for entry in prereg["frozen"]]:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_bytes((ROOT / path).read_bytes())
            with patch.object(prereg_pins, "REPO_ROOT", root):
                self.assertEqual(self.mt.revalidate_prereg()["verdict"], "HOLDS")
                terminal = root / PARSER_HOPS[-1]
                end = json.loads(terminal.read_text(encoding="utf-8"))
                live = {r["role"]: r for r in end["frozen"]}["parser"]
                self.assertNotIn("retired_for_future_comparisons", live)
                live["sha256_lf"] = "0" * 64
                terminal.write_text(json.dumps(end), encoding="utf-8")
                with self.assertRaises(self.mt.PreregMismatch) as caught:
                    self.mt.revalidate_prereg()
                self.assertIn(row["path"], str(caught.exception))
            resolved = prereg_pins.resolve_pin(
                prereg, row,
                prereg_path="experiments/transliteration_prereg.json",
                repo_root=root,
            )
        self.assertEqual(resolved["hops"], PARSER_HOPS)
        self.assertEqual(resolved["source"], PARSER_HOPS[-1])
        self.assertEqual(
            resolved["sha256_lf"], "0" * 64,
            "resolution did not follow the retirement to the successor pin",
        )
        self.assertNotEqual(
            resolved["sha256_lf"], _sha256_lf(ROOT / row["path"]),
            "a corrupted successor pin must disagree with the tree; if it "
            "agreed, retiring a row would be a way to launder a file out of "
            "every check it was under",
        )

    def test_a_retirement_naming_an_unrecorded_amendment_fails_loudly(self):
        """A pin deleted and a pin retired in writing are different things."""
        import prereg_pins

        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        row = {r["role"]: r for r in prereg["frozen"]}["parser"]
        row["retired_for_future_comparisons"]["amendment"] = "no-such-amendment"
        with self.assertRaises(prereg_pins.PinChainError):
            prereg_pins.resolve_pin(prereg, row, prereg_path="<test>")

    def test_a_pending_row_whose_file_exists_refuses_to_write(self) -> None:
        """A freeze written after the thing it froze is not a freeze."""
        prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
        prereg["pending"] = [{"path": "scripts/match_signatures.py",
                              "role": "invented", "sha256_lf": "pending"}]
        with tempfile.TemporaryDirectory() as tmp:
            injured = Path(tmp) / "prereg.json"
            injured.write_text(json.dumps(prereg), encoding="utf-8")
            with self.assertRaises(self.mt.PreregMismatch) as caught:
                self.mt.revalidate_prereg(injured)
        self.assertIn("still `pending`", str(caught.exception))

    def test_a_partial_corpus_says_its_cross_check_was_skipped(self) -> None:
        """Skipping is fine; skipping silently is not."""
        with tempfile.TemporaryDirectory() as tmp:
            data = _synthetic_corpus(Path(tmp) / "data",
                                     [("s.a", "a ≥ b"), ("s.b", "a >= b")])
            doc = self.mt.build_artifact(data)
        self.assertFalse(doc["over_the_committed_corpus"]["yes"])
        cross = doc["parse_rate"]["cross_check"]
        self.assertIsNone(cross["agrees"])
        self.assertIn("not_applicable", cross)

    def test_an_uncovered_head_is_reported_as_a_refusal_with_its_class(
            self) -> None:
        """The refusal path by injection rather than by accident.

        The committed corpus happens to hand this lane a set the lexicon covers
        completely. That is a fact about the corpus, not a property of the
        writer, and a refusal table that has never been non-empty is a table
        nobody has checked. So a statement with a head no lexicon row covers is
        written on purpose and its class asserted.
        """
        with tempfile.TemporaryDirectory() as tmp:
            data = _synthetic_corpus(Path(tmp) / "data", [
                ("s.covered", "a ≥ b"),
                ("s.uncovered", "NOSUCHHEAD(a) ≥ b"),
            ])
            doc = self.mt.build_artifact(data)
        trip = doc["round_trip"]
        self.assertEqual(trip["denominator"], 2)
        self.assertEqual(trip["served"], 1)
        self.assertEqual(trip["refused"], 1)
        self.assertEqual(trip["refusals_by_reason"], {"uncovered_head": 1})
        self.assertTrue(trip["partition_balances"])

    def test_two_runs_over_one_tree_are_byte_identical(self) -> None:
        """R5 at artifact scale, on a slice so it costs a second not a minute."""
        sources = ["a ≥ b", "a ≤ b", "1 + 2 ≥ 3",
                   "x*y ≤ z^2", "a >= b", "c = d"]
        rows = [("s.%d" % i, src) for i, src in enumerate(sources)]
        with tempfile.TemporaryDirectory() as tmp:
            data = _synthetic_corpus(Path(tmp) / "data", rows)
            first = self.mt.build_artifact(data)
            second = self.mt.build_artifact(data)

        def dump(doc: dict) -> str:
            return json.dumps(doc, indent=2, ensure_ascii=False)

        self.assertEqual(dump(first), dump(second))
        self.assertEqual(first["round_trip"]["denominator"], 4)

    @unittest.skipUnless(os.environ.get("COROLLARY_SLOW_TESTS") == "1",
                         "Historical and current sweeps require Git history and COROLLARY_SLOW_TESTS=1")
    def test_the_committed_artifact_regenerates(self) -> None:
        original = (ROOT / "experiments/transliteration_rate.json").read_bytes()
        self.assertEqual(archived_output(RATE_REV, "measure_transliteration.py"),
                         original.replace(b"\r\n", b"\n"))
        fresh = self.mt.build_artifact(ROOT / "data")
        reference = (ROOT / "experiments/results/transliteration_current.json").read_bytes()
        self.assertEqual(portable_rate(fresh), reference.replace(b"\r\n", b"\n"))
        committed = json.loads(original)
        self.assertEqual({k for k in committed.keys() | fresh.keys()
                          if k not in fresh or k not in committed or committed[k] != fresh[k]},
                         {"provenance", "prereg_revalidated"})

    def test_a_foreign_registration_source_cannot_be_normalized(self) -> None:
        gate = self.mt.revalidate_prereg()
        local = next(row for row in gate["revalidated"] if not row["retirement_hops"])
        local["live_pin_source"] = str(ROOT / "elsewhere" / PREREG_PATH.name)
        with self.assertRaisesRegex(ValueError, "registration source"):
            portable_rate({"prereg_revalidated": gate})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
