"""ADR 0097. Audit opened questions and freeze contrasts without running inference.

The public equations and Body boundary are evaluation metadata only. Only
the joined question goes to prepare(). Keep row ordinals and labels local.
Before checking the actual tensors, expect identical inputs in both blind
arms and some indistinguishable requests even with the fitted vocabulary.
Giving each distinct spelling its own ID should separate all remaining
conflicts. After seeing the fitted collisions, expect within-prompt word
equality alone to recover at least half. Neither check runs a model.

Freeze the roster before scoring. On all seeds compare raw and nonnegative
decisions against fixed sum, directed subtraction and absolute difference.
Count every public answer first, then exact programs on uniquely bound
questions and complete groups. ADR 0097 defines the predictions and controls.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
import re

import torch

import operation_data
from operation_program import Program, Python
import public_chat
from quantity_literals import Text, parse
import requested_program as reader
import terminal_data
import train_requested


SINGLE = re.compile(r"\( ([0-9]+(?:\.[0-9]+)?) ([-+*/]) ([0-9]+(?:\.[0-9]+)?) \)")
ARMS = ("words", "context", "shape")
SEEDS = (11, 23, 47)
ROSTER_SHA256 = "6c1952e8029393d0e9f103848b18216ef729a043663506cdedbb117f716a71b6"


@dataclass(frozen=True)
class Row:
    sample: tuple[Text, int]
    body: tuple[str, ...]
    answer: Fraction
    target: tuple[int, int, int] | None

    @property
    def match_key(self):
        text, start = self.sample
        return self.body, text.words[:start], len(text.words), text.positions


def target(text, equation, answer):
    """Bind only complete binary equations with two distinct, unique mentions."""
    match = SINGLE.fullmatch(equation)
    if not match:
        return None, "other_equation"
    a, b = Fraction(match[1]), Fraction(match[3])
    if a == b or text.values.count(a) != 1 or text.values.count(b) != 1:
        return None, "unbound"
    op = "+-*/".index(match[2])
    i, j = text.values.index(a), text.values.index(b)
    if op in (0, 2) and i > j:
        i, j = j, i
    choice = (op, i, j)
    result = Program.decode(choice).execute(text.values, Python)
    if result is None or result != answer:
        raise ValueError("Invalid or inconsistent binary equation")
    return choice, "bound"


def public_rows():
    _, count, expected = public_chat.PINS["SVAMP"]
    raw = (public_chat.DATA / "SVAMP.json").read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("SVAMP source changed")
    rows, counts = [], Counter()
    for item in json.loads(raw):
        body = item["Body"].strip()
        sample = reader.prepare(body + " " + item["Question"].strip())
        facts = parse(body)
        answer = public_chat.parse(str(item["Answer"]))
        if not sample or not facts or answer is None or sample[0].words[:len(facts.words)] != facts.words:
            raise ValueError("Unsupported SVAMP input or answer")
        choice, kind = target(sample[0], item["Equation"], answer)
        counts[kind] += 1
        rows.append(Row(sample, facts.words, answer, choice))
    if len(rows) != count:
        raise ValueError("SVAMP size changed")
    return rows, dict(counts)


def grouped(rows, key):
    """Preserve first occurrence and source order inside each group."""
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[key(row)].append(i)
    return list(groups.values())


def contrasts(rows, groups):
    """Select whole labelled subgroups, keeping repeated targets as well."""
    labelled = [[i for i in group if rows[i].target is not None] for group in groups]
    return [g for g in labelled if len({rows[i].target for i in g}) > 1]


def change(a, b):
    if a == b:
        return "same"
    same_pair = set(a[1:]) == set(b[1:])
    if a[0] != b[0]:
        return "operation" if same_pair else "operation_and_pair"
    return "direction" if same_pair else "pair"


def digest(value):
    return sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def split_risk(rows, groups):
    """Counterfactual only. Do not train on any part of SVAMP."""
    held = {i for i, row in enumerate(rows)
            if int(sha256(" ".join(row.sample[0].words).encode()).hexdigest(), 16) % 5 == 0}
    mixed = [g for g in groups if 0 < len(held.intersection(g)) < len(g)]
    return dict(held=len(held), mixed_groups=len(mixed), mixed_rows=sum(map(len, mixed)),
                held_with_train_sibling=sum(len(held.intersection(g)) for g in mixed))


def public_audit(rows, counts):
    bodies = grouped(rows, lambda r: r.body)
    matched = [g for g in grouped(rows, lambda r: r.match_key) if len(g) > 1]
    selected = contrasts(rows, matched)
    pairs = Counter(change(rows[i].target, rows[j].target)
                    for g in selected for i, j in combinations(g, 2))
    early = {i for i, row in enumerate(rows) if row.sample[1] < len(row.body)}
    labels = [row.target for row in rows]
    report = dict(
        total=len(rows), labels=counts, prompts=len({r.sample[0].words for r in rows}),
        bodies=len(bodies), repeated_bodies=sum(len(g) > 1 for g in bodies),
        repeated_rows=sum(len(g) for g in bodies if len(g) > 1),
        hypothetical_split=split_risk(rows, bodies),
        boundary_early=len(early), boundary_late=sum(r.sample[1] > len(r.body) for r in rows),
        matched_groups=len(matched), matched_rows=sum(map(len, matched)),
        contrasts=len(selected), contrast_rows=sum(map(len, selected)),
        contrast_sizes=dict(Counter(map(len, selected))),
        same_values=sum(rows[i].sample[0].values == rows[j].sample[0].values
                        for g in selected for i, j in combinations(g, 2)),
        changing_operation=sum(len({labels[i][0] for i in g}) > 1 for g in selected),
        early_groups=sum(bool(early.intersection(g)) for g in selected),
        pairs=dict(pairs), labels_sha256=digest(labels), groups_sha256=digest(selected),
        matched_sha256=digest(matched))
    return report, matched, selected


def check_encodings(rows, matched, selected, arm, vocab):
    """Compare all four actual input tensors, including links and padding."""
    inputs = reader.encode([r.sample for r in rows], vocab, arm)
    if len(inputs) != 4 or any(len(t) != len(rows) for t in inputs):
        raise ValueError("Changed reader input layout")

    def same(i, j):
        return all(torch.equal(t[i], t[j]) for t in inputs)

    if arm in ("context", "shape"):
        if any(not same(g[0], j) for g in matched for j in g[1:]):
            raise ValueError("Matched group leaks through a blind input")
    conflicts = {}
    for g in selected:
        pairs = [(i, j) for i, j in combinations(g, 2)
                 if rows[i].target != rows[j].target and same(i, j)]
        if pairs:
            conflicts[tuple(g)] = pairs
    return conflicts


def anonymous(row):
    """Within-prompt word equality, invariant under consistent renaming."""
    words = row.sample[0].words
    return tuple(words.index(w) for w in words)


def similarities(train, other):
    """Masked word-trigram Jaccard. Flag shared wording, never infer ancestry."""
    def shingles(words):
        return set(zip(words, words[1:], words[2:]))

    source = {i: shingles(w) for i, w in enumerate(train) if len(w) >= 8}
    query = {i: shingles(w) for i, w in enumerate(other) if len(w) >= 8}
    index = defaultdict(list)
    for i, grams in source.items():
        for gram in grams:
            index[gram].append(i)
    links, highest = [], 0.
    for j, grams in query.items():
        overlap = Counter(i for gram in grams for i in index[gram])
        for i, count in overlap.items():
            union = len(source[i]) + len(grams) - count
            highest = max(highest, count / union)
            if 2 * count >= union:
                links.append((i, j))
    return dict(train=len(source), other=len(query), maximum=round(highest, 4),
                links=len(links), links_sha256=digest(sorted(links))), {i for i, _ in links}


def chain_audit(rows):
    train, held, summary = terminal_data.chain_rows()
    if summary != json.loads(train_requested.REPORT.read_bytes())["inputs"]["chains"]:
        raise ValueError("Changed terminal split")
    first_train, first_held, original = operation_data.partition(
        operation_data.source(), terminal_data.svamp_words())
    if original != json.loads((train_requested.RESULTS / "operation_trial.json").read_bytes())["split"]:
        raise ValueError("Changed first-step split")
    samples = [[reader.prepare(q) for q, _ in part] for part in (train, held)]
    full = [[text.words for text, _ in part] for part in samples]
    prefixes = [[text.words[:start] for text, start in part] for part in samples]
    for words, prior in zip(full, (first_train, first_held), strict=True):
        if not set(words).issubset({text.words for text, _ in prior}):
            raise ValueError("Chain crossed a first-step partition")
    public = [r.sample[0].words for r in rows]
    if set(full[0]).intersection(full[1]) or set(full[0] + full[1]).intersection(public):
        raise ValueError("Shared masked prompt")
    near_held, x = similarities(*prefixes)
    near_public, y = similarities(prefixes[0], [r.body for r in rows])
    known = {chain for _, chain in train}
    return dict(train=len(train), held=len(held), same_first_step_split=True,
                distractors=[sum(len(text.values) > 3 for text, _ in part) for part in samples],
                unseen_chains=sum(chain not in known for _, chain in held),
                missing_boundary=[part.count(()) for part in prefixes],
                distinct_nonempty_prefixes=len(set(prefixes[0] + prefixes[1]) - {()}),
                full_held=similarities(*full)[0], full_svamp=similarities(full[0], public)[0],
                prefix_held=near_held, prefix_svamp=near_public, train_flagged=len(x | y))


def roster():
    rows, counts = public_rows()
    report, matched, selected = public_audit(rows, counts)
    models, *_ = train_requested.load()
    if set(models) != {f"{arm}-{seed}" for arm in ARMS for seed in SEEDS}:
        raise ValueError("Expected all nine ADR 0091 fits")
    collisions = {name: check_encodings(rows, matched, selected, model.arm, model.vocab)
                  for name, model in models.items()}
    words = collisions["words-11"]
    if any(words != collisions[f"words-{seed}"] for seed in SEEDS):
        raise ValueError("Word encoding conflicts differ between seeds")
    # Diagnostic only. No ids derived from public text ever reach a fit.
    vocab = {w: i for i, w in enumerate(sorted({w for r in rows for w in r.sample[0].words}), 2)}
    collisions["distinct_token_ids"] = check_encodings(rows, matched, selected, "words", vocab)
    pair_types = Counter()
    unresolved = Counter()
    for pairs in words.values():
        for i, j in pairs:
            kind = change(rows[i].target, rows[j].target)
            pair_types[kind] += 1
            if anonymous(rows[i]) == anonymous(rows[j]):
                unresolved[kind] += 1
    manifest = json.loads(train_requested.REPORT.read_bytes())
    result = dict(svamp=report, gsm8k=chain_audit(rows),
                  svamp_sha256=public_chat.PINS["SVAMP"][2],
                  weights_sha256=digest({k: v["sha256"] for k, v in manifest["weights"].items()}),
                  conflict_groups={name: len(groups) for name, groups in collisions.items()},
                  words_conflicts_sha256=digest(list(words.items())),
                  words_conflict_pairs=dict(pair_types), after_adding_equality=dict(unresolved))
    if digest(result) != ROSTER_SHA256:
        raise ValueError("Changed ADR 0097 audit, group roster or program labels")
    return result, rows, selected, models


if __name__ == "__main__":
    torch.set_num_threads(1)
    report, *_ = roster()
    print(json.dumps(report, indent=2, sort_keys=True))
