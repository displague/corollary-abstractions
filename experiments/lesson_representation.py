"""ADR 0166 representation diagnostic, before any reader/action or answer capture.

Predictions before measuring: each of the 32 opposite-map pairs in the alias
stratum and the 32 in the direct stratum will collide without the lesson and
under per-turn word bags. Full surfaces and history-wide repeated casefolded
identity will distinguish the opposite lessons, including the aliases whose
spelling is lost in the local scanner. Some frozen input pairs will collide,
and vocabulary lookup may collapse additional distinctions. The assignment
reader's features will be unavailable at the separate assignment turn, even
if the owners themselves are recognized. Direct cases can distinguish text
without requiring different answers. Distinguishability alone establishes
neither an interpretation nor a usable mapping.

Only scanner, feature and vocabulary serialization code runs. Empty-unit
and supplied-rate-word views are static input contexts, not observed session
states. No model is constructed, loaded for inference or run. Labels and
results are outside this diagnostic.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import torch

import assignment_reader
import deferred_reader as dr
import mention_ewt
from portion_fit import digest


HERE = Path(__file__).resolve().parent
WORD = re.compile(r"\d+|[^\W\d_]+")
VARIANTS = ("absent", "filler", "a", "a_reordered", "b", "b_reordered")
STAGES = ("lesson", "rate", "amounts", "assignment", "question", "why")
# Frozen receipt hashes from deferred_chat.FIT and deferred_chat.EXPANDED.
RECEIPTS = {
    "deferred": ("deferred_fit.json", "deferred-fits",
                 "cf43cc00432a68bc9be8774a99a5b95b98e0bfb08024bb72ce20b9cf0529bb6e"),
    "expanded": ("deferred_expanded.json", "deferred-expanded",
                 "f6a3379596cc2f4aa5113ad181ada2e03efb4754a9bd13de364b9cc181839f32"),
}


def schedule():
    """Map the ADR's canonical zero-based index to its shuffled input index."""
    order = sorted(range(192), key=lambda i: sha256(f"lesson-0166/{i}".encode()).digest())
    return {canonical: shuffled for shuffled, canonical in enumerate(order)}


def words(turn):
    return tuple(w.casefold() for w in WORD.findall(turn))


def anonymous(history):
    """First occurrence assigns a casefolded identity shared across all turns."""
    ids = {}
    return tuple(tuple(ids.setdefault(w, len(ids)) for w in words(turn)) for turn in history)


def contexts(history):
    """Static scanner contexts. Supply unit words only after the known rate turn."""
    rate = history[-5]
    tokens = words(rate)
    indices = [i for i, word in enumerate(tokens) if word.isdecimal()]
    units = tuple(tokens[i+1] for i in indices if i+1 < len(tokens) and tokens[i+1].isalpha())
    if len(indices) != 2 or len(set(units)) != 2:
        units = None
    return {"empty": [()] * len(history),
            "rate_words": None if units is None else [()] * (len(history)-4) + [units] * 4}


def frozen_vocabularies():
    """Read vocabulary metadata from each pinned checkpoint; never instantiate a reader."""
    vocabs, evidence = {}, {}
    for name, (ledger, folder, pin) in RECEIPTS.items():
        root = HERE / "results"
        try:
            raw = (root / ledger).read_text(encoding="utf8").encode()
            if sha256(raw).hexdigest() != pin:
                raise ValueError("Changed reader receipt")
            record = json.loads(raw)
            training = record["training"]
            if (training["ewt"] != mention_ewt.PINS["train"]
                    or training["common"] != digest(sorted(dr.common()))
                    or training["english"] != digest(sorted(dr.english()))
                    or training["labels"] != digest((dr.ACTIONS, dr.TAGS))):
                raise ValueError("Changed lexical inventory or labels")
        except (OSError, ValueError, KeyError) as error:
            evidence[name] = {"status": "unavailable", "reason": type(error).__name__, "receipt": pin}
            continue
        seeds = {}
        for seed in dr.SEEDS:
            ident = f"pointer-{seed}"
            try:
                spec = record["weights"][ident]
                data = (root / folder / (ident + ".pt")).read_bytes()
                if len(data) != spec["bytes"] or sha256(data).hexdigest() != spec["sha256"]:
                    raise ValueError("Changed reader checkpoint")
                item = torch.load(BytesIO(data), weights_only=True, map_location="cpu")
                vocab = item["vocab"]
                if (item["format"] != dr.FORMAT or item["arm"] != "pointer" or item["seed"] != seed
                        or digest(vocab) != record["vocab"]):
                    raise ValueError("Invalid reader vocabulary")
                vocabs[f"{name}-{seed}"] = vocab
                seeds[str(seed)] = {"status": "available", "vocabulary_sha256": digest(vocab),
                                    "checkpoint_sha256": spec["sha256"], "words": len(vocab)}
            except (OSError, ValueError, KeyError, RuntimeError) as error:
                seeds[str(seed)] = {"status": "unavailable", "reason": type(error).__name__}
        evidence[name] = {"receipt": pin, "seeds": seeds}
    return vocabs, evidence


def stage_names(history):
    return STAGES if len(history) == 6 else STAGES[1:]


def validate(histories):
    if len(histories) != 192 or len({tuple(h) for h in histories}) != 192:
        raise ValueError("Expected 192 distinct shuffled histories")
    by_index = schedule()
    groups = []
    for first in range(0, 192, len(VARIANTS)):
        indices = [by_index[first + i] for i in range(len(VARIANTS))]
        rows = [histories[i] for i in indices]
        if [len(h) for h in rows] != [5, 6, 6, 6, 6, 6] or any(
                tuple(h[-5:]) != tuple(rows[0]) for h in rows):
            raise ValueError(f"Changed suffix or schedule at canonical row {first}")
        if len({tuple(sorted(words(h[0]))) for h in rows[2:]}) != 1:
            raise ValueError(f"Changed lesson word bag at canonical row {first}")
        groups.append(indices)
    return groups


def increment(tables, stage, name, n=1):
    tables.setdefault(stage, Counter())[name] += n


def inspect(history, vocabs, stats, scanner_available=True):
    result = {
        "surface": tuple(history),
        "casefolded_words": tuple(map(words, history)),
        "anonymous_repeated_identity": anonymous(history),
        "word_bags": tuple(tuple(sorted(words(turn))) for turn in history),
        "without_lesson": tuple(history[-5:]),
    }
    for context, supplied in contexts(history).items():
        if supplied is None or not scanner_available:
            for stage in stage_names(history):
                increment(stats.setdefault(context, {}), stage, "context_unavailable")
            continue
        lines = tuple(dr.scan(turn, units) for turn, units in zip(history, supplied, strict=True))
        tokens = tuple(line.tokens if line is not None else None for line in lines)
        result[f"{context}/scan_tokens"] = tokens
        result[f"{context}/scan_tokens_and_names"] = tuple(
            (line.tokens, line.names) if line is not None else None for line in lines)
        for stage, line in zip(stage_names(history), lines, strict=True):
            bucket = stats.setdefault(context, {})
            increment(bucket, stage, "turns")
            if line is None:
                increment(bucket, stage, "scan_rejected")
                continue
            increment(bucket, stage, "scan_available")
            increment(bucket, stage, "tokens", len(line.tokens))
            increment(bucket, stage, "generic_word_tokens", sum(t in ("<word>", "<plural>") for t in line.tokens))
            increment(bucket, stage, "bound_unit_tokens", line.tokens.count("<bound>"))
            if assignment_reader.features(line):
                increment(bucket, stage, "assignment_features_available")
            else:
                increment(bucket, stage, "assignment_features_unavailable")
                if len(line.names) != 2:
                    increment(bucket, stage, "assignment_not_two_names")
                if len(line.numbers) != 2:
                    increment(bucket, stage, "assignment_not_two_literals")
        for key, vocab in vocabs.items():
            encoded = tuple(tuple(dr.encode(line, vocab)) if line is not None else None for line in lines)
            result[f"{context}/{key}"] = encoded
            for stage, row in zip(stage_names(history), encoded, strict=True):
                bucket = stats.setdefault(f"{context}/{key}", {})
                increment(bucket, stage, "turns")
                if row is None:
                    increment(bucket, stage, "not_encoded")
                else:
                    increment(bucket, stage, "encoded")
                    increment(bucket, stage, "unknown_index_1", row.count(1))
    return result


def relation(left, right):
    if left is None or right is None or any(v is None for v in left + right):
        return "unavailable"
    return "equal" if left == right else "different"


def measure(histories):
    """Compare opposite-map source representations on the fixed shuffled schedule."""
    groups = validate(histories)
    stats = {"alias": {}, "direct": {}}
    observed = {}
    lexical_input = {"status": "available", "ewt_train_sha256": mention_ewt.PINS["train"]}
    try:
        dr.common()
        dr.english()
    except (OSError, ValueError) as error:
        lexical_input.update(status="unavailable", reason=type(error).__name__)
    scanner_available = lexical_input["status"] == "available"
    vocabs, evidence = frozen_vocabularies() if scanner_available else ({}, {
        name: {"status": "unavailable", "reason": "lexical_input_unavailable", "receipt": record[2]}
        for name, record in RECEIPTS.items()})
    for group, indices in enumerate(groups):
        stratum = "alias" if group % 2 == 0 else "direct"
        for i in indices:
            observed[i] = inspect(histories[i], vocabs, stats[stratum], scanner_available)
    pairs, counts = [], {"alias": {}, "direct": {}}
    views = {view for row in observed.values() for view in row}
    for context in ("empty", "rate_words"):
        views.update(f"{context}/{name}" for name in ("scan_tokens", "scan_tokens_and_names"))
        views.update(f"{context}/{name}-{seed}" for name in RECEIPTS for seed in dr.SEEDS)
    views = sorted(views)
    for group, indices in enumerate(groups):
        stratum = "alias" if group % 2 == 0 else "direct"
        for a, b in ((2, 4), (3, 5)):
            i, j = indices[a], indices[b]
            outcomes = {}
            for view in views:
                left, right = observed[i].get(view), observed[j].get(view)
                history = relation(left, right)
                lesson = (None if view == "without_lesson" else relation(
                    None if left is None else left[:1], None if right is None else right[:1]))
                outcomes[view] = {"history": history, "lesson_turn": lesson}
                table = counts[stratum].setdefault(view, {})
                increment(table, "history", history)
                if lesson is not None:
                    increment(table, "lesson_turn", lesson)
            pairs.append({"writer": "AB"[group // 16], "situation": group // 4 % 4,
                          "person": group // 2 % 2, "stratum": stratum,
                          "variants": [VARIANTS[a], VARIANTS[b]], "shuffled_rows": [i, j],
                          "views": outcomes})
    return {"histories": len(histories), "opposite_pairs": len(pairs), "vocabularies": evidence,
            "lexical_input": lexical_input,
            "pair_counts": counts, "pair_details": pairs, "turn_counts": stats,
            "scope": {
                "empty": "All turns scanned with no previously bound units.",
                "rate_words": "Lesson and rate use empty units. After the rate, supply the alphabetic word immediately following each of its two decimal literals, without judging the rate. No actual prior state inferred.",
                "scan_tokens_and_names": "Local scan tokens plus external names, which are absent from the encoded model input. Raw text, literal values and source spans are also external.",
                "anonymous_repeated_identity": "All casefolded alphabetic and decimal word-run types receive a common history-wide first-occurrence ID, including unknown words; no lexical meanings supplied.",
                "word_bags": "Sorted casefolded word and decimal runs separately per turn, matching ADR vocabulary.",
                "assignment_features": "Actual assignment_reader.features eligibility; requires two locally discovered names and exactly two scanned literals in the same turn. It does not establish a hold action or execution.",
                "unknown": "Scanner word/plural placeholders differ from frozen vocabulary index 1; index 0 is padding. Rejected scan turns make history comparison unavailable and are never treated as encoded inputs.",
                "context": "No historical frame, unit decision, action output, vote, or downstream chat routing is inferred. In deferred_chat the neural vote additionally requires a prior frame or at least two numbers; the initial teaching turn has neither.",
                "interpretation": "Equal available inputs cannot separate a deterministic mapping under this static context. Different inputs alone imply no semantic capability. Direct wording retains the same answer under both lessons by registration.",
            }}
