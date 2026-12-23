"""Training exposure, anonymous identity and evaluation overlap. No evaluator labels."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import typed_fit
import typed_request as request
from typed_replay import ROOT, capture, loss, old
from owner_choice import plain


def features(words, vocab):
    return tuple(1 if request.reader.number(w) is not None else vocab.get(w, 2) for w in words)


def exposure(raw, vocab, token_rows, codes):
    data = [request.reader.tokens(s) for s in raw]
    eligible = [w for w in data if len(w) <= request.reader.WIDTH]
    return dict(total=len(data), within_width=len(eligible), word_matches=sum(w in token_rows for w in eligible),
                encoded_matches=sum(features(w, vocab) in codes for w in eligible))


def identities(rows, panel, vocab):
    tests = Counter()
    encoded = set()
    for i in range(0, len(rows), 3):
        _, match, change = rows[i:i+3]
        words, y, tags = match
        second, eligibility, other_tags = change
        if not y:
            continue
        if not eligibility or tags != other_tags:
            raise ValueError("Expected matched role positions")
        left, right = tags.index(1), tags.index(2)
        if (words[left] != words[right] or second[left] == second[right]
                or any(a != b for j, (a, b) in enumerate(zip(words, second, strict=True)) if j != right)):
            raise ValueError("Expected only the queried name to change")
        ids = features(words, vocab)
        if ids != features(second, vocab):
            raise ValueError("Name identity leaked into learned features")
        encoded.add(ids)
        tests["pairs"] += 1
        tests["buy_without_bought_or_market"] += int("buy" in words and not {"bought", "market"}.intersection(words))
        a = request.roles(words, panel, 0)
        b = request.roles(second, panel, 0)
        c = request.roles(second, panel, 0, check=False)
        tests["admit_matching"] += int(a is not None)
        tests["admit_mismatch"] += int(b is not None)
        tests["unbound_mismatch"] += int(c is not None)
        tests["both_with_addresses"] += int(a is not None and a["people"] == [left, right] and b is None)
    return dict(**tests, distinct_inputs=len(encoded))


def audit(fresh):
    models = request.models()
    vocab = models[0].vocab
    fits = request.inventory_panel.qualify(models, request.expression_engine.BINARY)
    rows = typed_fit.lessons(audit_tokens=True)
    ledger = json.loads((request.ROOT/"typed_fit.json").read_bytes())
    if typed_fit.inventory_context.digest(rows) != ledger["training"]:
        raise ValueError("Training changed")
    targets = defaultdict(set)
    all_words = set()
    for words, y, tags in rows:
        encoded = features(words, vocab)
        all_words.add(words)
        targets[encoded].add((y, tuple(tags)))
    checks = {}
    for name, raw in (("earlier", old.fresh.schedule()),
                      ("recent", capture.pairs(ROOT/"count_source_blind.json")), ("fresh", fresh)):
        checks[name] = {k: exposure([" ".join(lines) for lines in schedule], vocab, all_words, targets)
                        for k, schedule in capture.schedules(raw).items() if k != "split"}
        checks[name]["source"] = exposure([scene for scene, _ in raw], vocab, all_words, targets)
    for task in loss.public_chat.PINS:
        checks[task] = exposure([q for q, _ in loss.public_chat.cases(task)], vocab, all_words, targets)
    return dict(ledger=request.PIN, writer=sha256(json.dumps(fresh).encode()).hexdigest(),
                examples=len(rows), distinct_words=len(all_words), distinct_inputs=len(targets),
                conflicting_labels=sum(len(v) > 1 for v in targets.values()),
                conflicting_eligibility=sum(len({k[0] for k in v}) > 1 for v in targets.values()),
                identities=identities(list(typed_fit.generated()), fits, vocab), overlap=checks)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(audit(json.load(sys.stdin.buffer)), indent=2, sort_keys=True))
