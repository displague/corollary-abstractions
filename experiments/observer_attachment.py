"""ADR 0214: Tiny shared EWT-trained person-to-role / person-to-action attachment scorer.

Trains on UD English EWT r2.19 (CC BY-SA 4.0) dependency attachments without any
evaluation names or phrase rules, then compares at matched coverage against
position, repeat, filtered_prefix, and filtered_wordnet on the two opened ADR 0150
sets (links_blind.json and links_repeat.json).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import random
import re
from statistics import median
import sys
from time import perf_counter_ns

import torch
import torch.nn as nn

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import links_capture
import links_score
import mention_ewt
import people_fit
from quantity_literals import NUM
import role_derivations


HERE = Path(__file__).resolve().parent
SEEDS = (11, 23, 47)
DIRECT_RELS = frozenset({"nsubj", "nsubj:pass", "obj", "iobj", "obl", "nmod", "appos"})
TARGET_UPOS = frozenset({"VERB", "NOUN", "NUM"})
BOUNDARY_PUNCT = frozenset({".", ",", ";", ":", "(", ")"})
COMPLEMENTIZERS = frozenset({"that", "which", "who", "whom", "whose", "when", "while", "where", "if", "because", "although"})
COORDINATORS = frozenset({"and", "or", "but", "nor", "yet"})
PREPOSITIONS = frozenset({"for", "by", "to", "from", "with", "of", "as", "at", "in", "on"})
HASH_BUCKETS = 256
EMB_DIM = 16
HIDDEN_DIM = 48


def _conllu_sentences(split: str):
    """Yield raw CoNLL-U token records (form, upos, head, deprel) from pinned EWT."""
    if split not in mention_ewt.PINS:
        raise ValueError(f"Unknown EWT split: {split}")
    data = (mention_ewt.ARCHIVE / f"en_ewt-ud-{split}.conllu").read_bytes()
    if sha256(data).hexdigest() != mention_ewt.PINS[split]:
        raise ValueError(f"Changed EWT {split} archive")
    for block in data.decode("utf-8").replace("\r\n", "\n").split("\n\n"):
        rows = []
        for line in block.split("\n"):
            if not line or line.startswith("#"):
                continue
            fields = line.split("\t")
            if len(fields) != 10 or re.fullmatch(r"[0-9]+[-.][0-9]+", fields[0]):
                continue
            if fields[0] != str(len(rows) + 1):
                break
            rows.append((fields[1], fields[3], int(fields[6]) if fields[6].isdigit() else 0, fields[7]))
        else:
            if rows:
                yield rows


def _hash_idx(tag: str) -> int:
    return int.from_bytes(sha256(tag.encode("utf-8")).digest()[:4], "little") % HASH_BUCKETS


def _word_bucket(tok: str) -> int:
    low = tok.lower()
    if tok == NUM or low.isdigit():
        return _hash_idx("SHAPE:NUM")
    if tok in people_fit.SLOTS:
        return _hash_idx("SHAPE:SLOT")
    if tok in BOUNDARY_PUNCT:
        return _hash_idx(f"PUNCT:{tok}")
    if low in COMPLEMENTIZERS:
        return _hash_idx(f"COMP:{low}")
    if low in COORDINATORS:
        return _hash_idx(f"COORD:{low}")
    if low in PREPOSITIONS:
        return _hash_idx(f"PREP:{low}")
    if len(low) >= 3:
        return _hash_idx(f"SUF:{low[-3:]}")
    return _hash_idx(f"TOK:{low}")


def pair_features(tokens: list[str], m: int, t: int, entity_positions: set[int] | None = None) -> tuple[list[float], list[int]]:
    """Extract structural + hashed local context features for candidate (mention m, target t)."""
    n = max(1, len(tokens))
    lo, hi = min(m, t), max(m, t)
    between = tokens[lo + 1 : hi]
    sent_breaks = sum(1 for w in between if w in {".", ";", ":"})
    commas = sum(1 for w in between if w == ",")
    comps = sum(1 for w in between if w.lower() in COMPLEMENTIZERS)
    coords = sum(1 for w in between if w.lower() in COORDINATORS)
    preps = sum(1 for w in between if w.lower() in PREPOSITIONS)
    if entity_positions is None:
        intervening_ent = sum(
            1 for idx in range(lo + 1, hi)
            if tokens[idx] in people_fit.SLOTS or (tokens[idx][:1].isupper() and tokens[idx].isalpha())
        )
    else:
        intervening_ent = sum(1 for idx in range(lo + 1, hi) if idx in entity_positions)

    dist = t - m
    abs_d = abs(dist)
    sign = 1.0 if dist > 0 else (-1.0 if dist < 0 else 0.0)
    m_prev = tokens[m - 1].lower() if m > 0 else "<bos>"
    m_next = tokens[m + 1].lower() if m + 1 < len(tokens) else "<eos>"
    t_prev = tokens[t - 1].lower() if t > 0 else "<bos>"
    t_next = tokens[t + 1].lower() if t + 1 < len(tokens) else "<eos>"

    scalars = [
        sign,
        dist / float(n),
        min(abs_d, 32) / 32.0,
        1.0 if abs_d == 1 else 0.0,
        1.0 if abs_d == 2 else 0.0,
        1.0 if 3 <= abs_d <= 5 else 0.0,
        1.0 if abs_d > 8 else 0.0,
        min(sent_breaks, 3) / 3.0,
        1.0 if sent_breaks > 0 else 0.0,
        min(commas, 3) / 3.0,
        min(comps, 2) / 2.0,
        1.0 if comps > 0 else 0.0,
        min(coords, 2) / 2.0,
        min(preps, 3) / 3.0,
        min(intervening_ent, 4) / 4.0,
        1.0 if intervening_ent > 0 else 0.0,
        1.0 if m_prev in PREPOSITIONS else 0.0,
        1.0 if m_prev in COMPLEMENTIZERS else 0.0,
        1.0 if m_prev in COORDINATORS else 0.0,
        1.0 if m_next == "," else 0.0,
        1.0 if t_prev in PREPOSITIONS else 0.0,
        1.0 if t_prev in {"the", "a", "an"} else 0.0,
        1.0 if t_next == NUM else 0.0,
        1.0 if tokens[t] == NUM else 0.0,
    ]
    ctx_ids = [
        _word_bucket(tokens[m - 1] if m > 0 else "<bos>"),
        _word_bucket(tokens[m + 1] if m + 1 < len(tokens) else "<eos>"),
        _word_bucket(tokens[t - 1] if t > 0 else "<bos>"),
        _word_bucket(tokens[t]),
        _word_bucket(tokens[t + 1] if t + 1 < len(tokens) else "<eos>"),
    ]
    return scalars, ctx_ids


SCALAR_DIM = 24
CTX_SLOTS = 5


class AttachmentScorer(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(HASH_BUCKETS, EMB_DIM)
        in_dim = SCALAR_DIM + CTX_SLOTS * EMB_DIM
        self.net = nn.Sequential(
            nn.Linear(in_dim, HIDDEN_DIM),
            nn.ReLU(),
            nn.Linear(HIDDEN_DIM, HIDDEN_DIM // 2),
            nn.ReLU(),
            nn.Linear(HIDDEN_DIM // 2, 1),
        )

    def forward(self, scalars: torch.Tensor, ctx_ids: torch.Tensor) -> torch.Tensor:
        e = self.emb(ctx_ids).reshape(ctx_ids.shape[0], -1)
        return self.net(torch.cat([scalars, e], dim=-1)).squeeze(-1)


def _anonymize_ewt_tokens(rows) -> list[str]:
    """Map EWT tokens the same way as inference: PROPN -> SLOT_*, NUM/digits -> NUM."""
    tokens = []
    slot_idx = 0
    for form, upos, _, _ in rows:
        if upos == "PROPN":
            tokens.append(people_fit.SLOTS[slot_idx % len(people_fit.SLOTS)])
            slot_idx += 1
        elif upos == "NUM" or form.isdigit():
            tokens.append(NUM)
        else:
            tokens.append(form)
    return tokens


def build_ewt_examples(split: str, max_sentences: int | None = None):
    """Extract (scalars, ctx_ids, label) pairs from pinned EWT dependencies."""
    rng = random.Random(17 if split == "train" else 29)
    scalars_list, ctx_list, labels = [], [], []
    sent_count = 0
    for rows in _conllu_sentences(split):
        if max_sentences is not None and sent_count >= max_sentences:
            break
        raw_tokens = [r[0] for r in rows]
        if len(raw_tokens) > 96 or any(not t.isascii() for t in raw_tokens):
            continue
        tokens = _anonymize_ewt_tokens(rows)
        ent_pos = {i for i, (_, upos, _, _) in enumerate(rows) if upos == "PROPN"}
        if not ent_pos:
            continue
        targets = [i for i, (form, upos, _, _) in enumerate(rows) if upos in TARGET_UPOS and form.isalnum()]
        if not targets:
            continue
        pos_pairs = set()
        for m in ent_pos:
            _, _, head, deprel = rows[m]
            if head > 0 and deprel in DIRECT_RELS and (head - 1) in targets:
                pos_pairs.add((m, head - 1))
        for t in targets:
            _, _, head, deprel = rows[t]
            if head > 0 and deprel in {"appos", "nmod"} and (head - 1) in ent_pos:
                pos_pairs.add((head - 1, t))
        if not pos_pairs:
            continue
        sent_count += 1
        neg_candidates = [
            (m, t) for m in ent_pos for t in targets
            if (m, t) not in pos_pairs and m != t and abs(m - t) <= 32
        ]
        rng.shuffle(neg_candidates)
        for m, t in pos_pairs:
            s, c = pair_features(tokens, m, t, ent_pos)
            scalars_list.append(s)
            ctx_list.append(c)
            labels.append(1.0)
        for m, t in neg_candidates[: min(len(neg_candidates), 2 * len(pos_pairs))]:
            s, c = pair_features(tokens, m, t, ent_pos)
            scalars_list.append(s)
            ctx_list.append(c)
            labels.append(0.0)
    return (
        torch.tensor(scalars_list, dtype=torch.float32),
        torch.tensor(ctx_list, dtype=torch.long),
        torch.tensor(labels, dtype=torch.float32),
    )


def train_scorer(seed: int, train_data, dev_data, epochs: int = 12, batch_size: int = 256):
    torch.manual_seed(seed)
    model = AttachmentScorer()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-4)
    loss_fn = nn.BCEWithLogitsLoss()
    xs, xc, y = train_data
    n = xs.shape[0]
    g = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        model.train()
        perm = torch.randperm(n, generator=g)
        for start in range(0, n, batch_size):
            idx = perm[start : start + batch_size]
            opt.zero_grad()
            logits = model(xs[idx], xc[idx])
            loss = loss_fn(logits, y[idx])
            loss.backward()
            opt.step()
    model.eval()
    with torch.inference_mode():
        d_logits = model(dev_data[0], dev_data[1])
        d_acc = float(((d_logits > 0).float() == dev_data[2]).float().mean().item())
    return model, d_acc


def score_pair(model: AttachmentScorer, seq: list[str], m: int, t: int, entity_positions: set[int]) -> float:
    s, c = pair_features(seq, m, t, entity_positions)
    with torch.inference_mode():
        logit = model(
            torch.tensor([s], dtype=torch.float32),
            torch.tensor([c], dtype=torch.long),
        ).item()
    return float(torch.nn.functional.softplus(torch.tensor(-logit)).item())


def attachment_matcher(seq: list[str], names: list[str], model: AttachmentScorer, lexicon, people, margin: float = 0.0):
    """Score (name, amount) pairs using EWT-trained attachment cost over OEWN person-noun bridges."""
    amounts = [i for i, token in enumerate(seq) if token == NUM]
    if len(amounts) != 2:
        return dict(owners=[], reason="tokenization")
    arcs = links_capture.bridges(seq, "wordnet", lexicon, people)
    ent_pos = {i for i, tok in enumerate(seq) if tok in people_fit.SLOTS}
    direct, linked = {}, {}
    for name, slot in zip(names, people_fit.SLOTS):
        positions = [i for i, token in enumerate(seq) if token == slot]
        for n in amounts:
            best_direct = min(
                (score_pair(model, seq, m, n, ent_pos), m) for m in positions
            )
            direct[name, n] = links_capture.PathCost(best_direct[0], "", best_direct[1], -1, -1, n, ())
            options = []
            for i, j, evidence in arcs:
                best_m = min((score_pair(model, seq, m, i, ent_pos), m) for m in positions)
                role_to_amt = score_pair(model, seq, j, n, ent_pos)
                cost = best_m[0] + role_to_amt
                options.append(links_capture.PathCost(cost, seq[i], best_m[1], i, j, n, evidence))
            linked[name, n] = options

    a, b = amounts
    via, fallback = {}, {}
    for x, y in permutations(names, 2):
        fallback[x, y] = (direct[x, a], direct[y, b])
        options = [
            (left.cost + right.cost, left, right)
            for left, right in product(linked[x, a], linked[y, b])
            if left.word != right.word and seq[left.again] != seq[right.again]
            and len({left.first, left.again, right.first, right.again}) == 4
        ]
        if options:
            via[x, y] = min(options)[1:]
    pool = via if via else fallback
    if not pool:
        return dict(owners=[], reason="no_pair")
    costs = sorted((sum(p.cost for p in paths), owners) for owners, paths in pool.items())
    best_cost, owners = costs[0]
    second_cost = costs[1][0] if len(costs) > 1 else float("inf")
    if len(costs) > 1 and (second_cost - best_cost) <= margin:
        return dict(owners=[], reason="margin_abstain", margin=second_cost - best_cost)
    return dict(
        owners=list(owners),
        reason="linked" if via else "position",
        margin=second_cost - best_cost,
        evidence=[asdict(p) for p in pool[owners]],
    )


def _load_dataset(msg_file: str, key_file: str):
    rows = json.loads((HERE / msg_file).read_bytes())
    keys = json.loads((HERE / key_file).read_bytes())
    return rows, keys


def _observer_and_splits(rows, keys, preds):
    """Count right, wrong, unanswered, observer assignments, partial writes, and denial/pending outcomes."""
    right = wrong = unanswered = extra = quiet = observer_wrongs = 0
    denial_total = denial_extra = pending_total = pending_extra = 0
    for row, key, pred in zip(rows, keys, preds, strict=True):
        want = key["owners"]
        got = pred["owners"]
        if not want:
            reason_low = key["reason"].lower()
            text_low = row["text"].lower()
            is_denial = "deni" in reason_low or "no order" in reason_low or "neither worker" in reason_low or "denied" in text_low
            is_pending = "pending" in reason_low or "await" in reason_low or "fell through" in reason_low
            if is_denial:
                denial_total += 1
                if got:
                    denial_extra += 1
            if is_pending:
                pending_total += 1
                if got:
                    pending_extra += 1
            if got:
                extra += 1
            else:
                quiet += 1
        else:
            if not got:
                unanswered += 1
            elif list(got) == list(want):
                right += 1
            else:
                wrong += 1
                if set(got) != set(want):
                    observer_wrongs += 1
    return dict(
        right=right, wrong=wrong, unanswered=unanswered,
        observer_assignments=observer_wrongs,
        partial_writes=0,
        extra=extra, quiet=quiet,
        denials=f"{denial_extra}/{denial_total} extra",
        pending=f"{pending_extra}/{pending_total} extra",
    )


def calibrate_ewt_dev_margin(model: AttachmentScorer, target_precision: float = 0.85) -> float:
    """Calibrate margin threshold tau on ewt-dev before touching any evaluation message set."""
    candidates = []
    model.eval()
    with torch.inference_mode():
        for rows in _conllu_sentences("dev"):
            raw_tokens = [r[0] for r in rows]
            if len(raw_tokens) > 96 or any(not t.isascii() for t in raw_tokens):
                continue
            tokens = _anonymize_ewt_tokens(rows)
            ent_pos = sorted(i for i, (_, upos, _, _) in enumerate(rows) if upos == "PROPN")
            if len(ent_pos) < 2:
                continue
            targets = [i for i, (form, upos, _, _) in enumerate(rows) if upos in TARGET_UPOS and form.isalnum()]
            for t in targets:
                _, _, head, deprel = rows[t]
                gold_m = set()
                for m in ent_pos:
                    _, _, mh, mrel = rows[m]
                    if mh - 1 == t and mrel in DIRECT_RELS:
                        gold_m.add(m)
                if head - 1 in ent_pos and deprel in {"appos", "nmod"}:
                    gold_m.add(head - 1)
                if len(gold_m) != 1:
                    continue
                scored = sorted((score_pair(model, tokens, m, t, set(ent_pos)), m) for m in ent_pos)
                margin = scored[1][0] - scored[0][0]
                correct = scored[0][1] in gold_m
                candidates.append((margin, correct))
    candidates.sort(key=lambda x: x[0])
    for i, (m_val, _) in enumerate(candidates):
        tail = candidates[i:]
        if len(tail) >= 20 and (sum(c for _, c in tail) / len(tail)) >= target_precision:
            return float(m_val)
    return 0.0


def paired_diff(keys, base_preds, new_preds):
    """Paired per-case gains and losses on positive pairs vs filtered_wordnet."""
    gained, lost = [], []
    for idx, (k, bp, np_) in enumerate(zip(keys, base_preds, new_preds, strict=True)):
        if not k["owners"]:
            continue
        b_ok = list(bp["owners"]) == list(k["owners"])
        n_ok = list(np_["owners"]) == list(k["owners"])
        if n_ok and not b_ok:
            gained.append(idx)
        elif b_ok and not n_ok:
            lost.append(idx)
    return gained, lost


def run_study():
    torch.set_num_threads(1)
    lexicon, people = role_derivations.typed()
    train_data = build_ewt_examples("train")
    dev_data = build_ewt_examples("dev")
    param_count = sum(p.numel() for p in AttachmentScorer().parameters())
    print(f"EWT train pairs: {len(train_data[2])}, dev pairs: {len(dev_data[2])}, model params: {param_count}")

    sets = {
        "blind": _load_dataset("links_blind.json", "links_keys.json"),
        "repeat": _load_dataset("links_repeat.json", "links_repeat_keys.json"),
    }

    # Baseline methods at their native coverage
    wn_preds = {}
    for set_name, (rows, keys) in sets.items():
        print(f"\n=== {set_name} baselines ===")
        for mode_label, mode, use_people in [
            ("position", "position", None),
            ("exact_repeat", "repeat", people),
            ("filtered_prefix", "prefix", people),
            ("filtered_wordnet", "wordnet", people),
        ]:
            preds = []
            for row in rows:
                seq, names = people_fit.anonymize(row["text"], row["source"], row["output"], "ordered")
                preds.append(links_capture.matcher(seq, names, mode, lexicon, use_people))
            if mode_label == "filtered_wordnet":
                wn_preds[set_name] = preds
            stats = _observer_and_splits(rows, keys, preds)
            print(f"  {mode_label:18s}: {stats}")

    # Learned attachment scorer across 3 seeds, primary (ewt-dev tau) + secondary (top-k)
    for seed in SEEDS:
        model, dev_acc = train_scorer(seed, train_data, dev_data)
        tau = calibrate_ewt_dev_margin(model, target_precision=0.85)
        print(f"\n=== Seed {seed} (ewt-dev acc={dev_acc:.4f}, dev_tau={tau:.4f}) ===")
        for set_name, (rows, keys) in sets.items():
            raw_preds = []
            t0 = perf_counter_ns()
            for row in rows:
                seq, names = people_fit.anonymize(row["text"], row["source"], row["output"], "ordered")
                raw_preds.append(attachment_matcher(seq, names, model, lexicon, people, margin=0.0))
            elapsed_ms = (perf_counter_ns() - t0) / 1e6

            # Primary rule: fixed ewt-dev threshold tau
            prim_preds = [
                p if (p["owners"] and p.get("margin", 0.0) >= tau) else dict(owners=[], reason="dev_tau_abstain")
                for p in raw_preds
            ]
            # Secondary rule: top-k by margin (k = filtered_wordnet answered count across all 56 messages, key-blind)
            k_base = sum(1 for p in wn_preds[set_name] if p["owners"])
            all_margins = sorted((p.get("margin", 0.0) for p in raw_preds if p["owners"]), reverse=True)
            k_cut = all_margins[k_base - 1] - 1e-9 if len(all_margins) >= k_base else 0.0
            sec_preds = [
                p if (p["owners"] and p.get("margin", 0.0) >= k_cut) else dict(owners=[], reason="topk_abstain")
                for p in raw_preds
            ]

            g_p, l_p = paired_diff(keys, wn_preds[set_name], prim_preds)
            g_s, l_s = paired_diff(keys, wn_preds[set_name], sec_preds)
            print(f"  {set_name} raw     ({elapsed_ms:.1f} ms): {_observer_and_splits(rows, keys, raw_preds)}")
            print(f"  {set_name} primary (tau={tau:.3f}): {_observer_and_splits(rows, keys, prim_preds)} | gain={g_p} loss={l_p}")
            print(f"  {set_name} top-k   (k={k_base}):     {_observer_and_splits(rows, keys, sec_preds)} | gain={g_s} loss={l_s}")


if __name__ == "__main__":
    run_study()
