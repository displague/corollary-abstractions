"""ADR 0079. Cross report placement with voice on another set of unseen verbs."""
import argparse
from collections import Counter
from hashlib import sha256
import json

import torch

from dialogue import Chat
from direction_checks import matched
from owned import request
import participant_checks as checks
from participant_reader import ROOT, SEEDS, lexicon
import participant_trial as prior
from person_history import Registry, digest, offline, persist, state
import train_alignment as training
import verb_alignment as reader

HISTORY = ROOT / "alignment_history.json"
CASES = ROOT / "alignment_cases.json"
OUTPUT = ROOT / "alignment_trial.json"


def gate(counts, panel, turn):
    votes = [net.predict(turn) for net in panel.models]
    for seed, v in zip(SEEDS, votes, strict=True):
        counts[str(seed)+"_active"] += v is not None
    counts["active"] += sum(v is not None for v in votes) >= 2
    return votes


def negative_gate(panel):
    counts = Counter()
    for cases in json.loads(prior.GUARDS.read_bytes()).values():
        for case in cases:
            (facts, _), targets, _, _ = prior.family(case, keep_unreadable=True)
            for claim in (*facts, *targets.values()):
                turn = request(claim.text)
                if turn is not None:
                    counts["parsed"] += 1
                    gate(counts, panel, turn)
    return dict(counts)


def localization(cases, after, panel, aligned):
    """Separate finding both links from orienting them. Ties never supply a role."""
    counts = Counter()
    for case in cases:
        for pair in checks.reversals(case, after):
            for first, second in (pair, pair[::-1]):
                counts["turns"] += 1
                turn = request(first.text)
                if turn is None:
                    counts["blocked"] += 1
                    continue
                votes = gate(counts, panel, turn)
                if not aligned:
                    continue
                tokens = turn.tokens
                people = sorted(tokens.index(p.speaker) for p in pair)
                verbs = sorted(tokens.index(case[k].casefold()) for k in ("sender_verb", "listener_verb"))
                desired = tuple(people+verbs)
                links = Counter(v[4:] if v else None for v in votes)
                choice, n = links.most_common(1)[0]
                if n < 2:
                    counts["split"] += 1
                elif choice is None:
                    counts["deferred"] += 1
                else:
                    counts["correct_links" if choice == desired else "wrong_links"] += 1
    return dict(counts)


def compare(groups, systems, tokens, domains, weights):
    if (len(groups) != 2 or any(len(g) != 12 for g in groups.values())
            or len({c["name"] for g in groups.values() for c in g}) != 24):
        raise ValueError("Bad cohort")
    results = {}
    for key, cases in groups.items():
        after = key in ("b", "d")
        baseline = prior.audit(cases, after, tokens, domains, weights)
        records = results[key] = dict(baseline=baseline)
        print(key, "baseline", baseline["counts"], "seen", baseline["seen"],
              "missing", baseline["missing"], flush=True)
        for arm, (make, panel, pool) in systems.items():
            rec = records[arm] = checks.evaluate(cases, after, make, panel, pool, SEEDS)
            rec["links"] = localization(cases, after, panel, arm == "aligned")
            print(key, arm, rec["counts"], rec.get("links", ""), flush=True)
    return results


def create(binding, vocab):
    panel = binding.load()
    if not panel or any(model.vocab != vocab for model in panel.models):
        raise ValueError("Incompatible reader or vocabulary")
    chat = Chat(lessons=True)
    chat.participant_binding = binding

    def make():
        chat._clear()
        return chat

    return make, panel


def run(history):
    files = (prior.HISTORY, prior.OLD, prior.GUARDS, prior.CASES, prior.RESULT)
    previous = json.loads(prior.RESULT.read_bytes())
    sources = {p.name: prior.digest_lf(p) for p in files}
    if any(previous["sources"][p.name] != sources[p.name] for p in files[:-1]):
        raise ValueError("Changed reference")
    hashes = dict(previous["hashes"])
    for arm in reader.ARMS:
        for seed in SEEDS:
            p = reader.path(ROOT, arm, seed)
            hashes[p.relative_to(ROOT).as_posix()] = digest(p)
    if any(digest(ROOT/k) != h for k, h in hashes.items()):
        raise ValueError("Changed reader")

    domains = lexicon.load()
    data, vocab, weights = training.examples(domains)
    if weights != previous["weights"] or lexicon.SHA256 != previous["wordnet"]:
        raise ValueError("Different lexical evidence")
    audits, pools = {}, {}
    tokens = {w for turn, _, _ in data for w in turn.tokens}
    for arm in reader.ARMS:
        labeled = list(training.labels(data, arm))
        x, _, audits[arm] = training.previous.arrays(labeled, vocab, domains)
        audits[arm]["inputs"] = sha256(x.tobytes()).hexdigest()
        pools[arm] = {sha256(z.tobytes()).digest() for z in x}
        if audits[arm]["conflicts"]:
            raise ValueError("Conflicting examples")
    if audits["aligned"]["inputs"] != audits["direct"]["inputs"]:
        raise ValueError("Different training inputs")
    registry = Registry()
    reader.register(registry, ROOT, audits, weights)
    systems = {a: (*create(registry.bind("participants", 1, name=a), vocab), pools[a])
               for a in reader.ARMS}
    if not history:
        original, old_vocab = training.previous.examples()
        tokens.update(w for t, _ in original for w in t.tokens)
        x, _, audit = training.previous.arrays(original, old_vocab, domains)
        if audit != previous["training"]["external"]:
            raise ValueError("Reference training changed")
        make, panel = prior.system("external", dict(external=audit["digest"]), old_vocab)
        systems["external"] = make, panel, {sha256(z.tobytes()).digest() for z in x}
    meta = dict(training=audits, hashes=hashes, weights=weights, wordnet=lexicon.SHA256)
    models = [m for _, panel, _ in systems.values() for m in panel.models]
    initial = [state(m) for m in models]
    if history:
        known = {k: [dict(matched(c, k == "b"), sender_verb="said", listener_verb="heard")
                     for c in cases] for k, cases in json.loads(prior.OLD.read_bytes()).items()}
        guards = {a: dict(**prior.controls(make, panel), gate=negative_gate(panel))
                  for a, (make, panel, _) in systems.items()}
        print("guards", {a: g["counts"] for a, g in guards.items()}, flush=True)
        result = dict(guards=guards, known=compare(known, systems, tokens, domains, weights),
                      opened=compare(json.loads(prior.CASES.read_bytes()), systems, tokens, domains, weights))
    else:
        saved = json.loads(HISTORY.read_bytes())
        if saved["sources"] != sources or any(saved[k] != v for k, v in meta.items()):
            raise ValueError("Changed development lock")
        files += (HISTORY, CASES)
        sources.update({p.name: prior.digest_lf(p) for p in (HISTORY, CASES)})
        fresh = json.loads(CASES.read_bytes())
        if set(fresh) != {"c", "d"}:
            raise ValueError("Missing independent groups")
        opened = [c for g in json.loads(prior.CASES.read_bytes()).values() for c in g]
        familiar = {c["name"] for g in json.loads(prior.OLD.read_bytes()).values() for c in g}
        objects = {c["name"] for g in fresh.values() for c in g}
        old_verbs = {c[k].casefold() for c in opened for k in ("sender_verb", "listener_verb")}
        new_verbs = {c[k].casefold() for g in fresh.values() for c in g
                     for k in ("sender_verb", "listener_verb")}
        result = dict(fresh=compare(fresh, systems, tokens, domains, weights),
                      object_overlap=sorted(objects & (tokens | familiar | {c["name"] for c in opened})),
                      repeated_verbs=sorted(old_verbs & new_verbs), verbs=sorted(new_verbs))
    if (initial != [state(m) for m in models] or any(digest(ROOT/k) != h for k, h in hashes.items())
            or any(prior.digest_lf(p) != sources[p.name] for p in files)):
        raise ValueError("Weights or cases changed during inference")
    return dict(sources=sources, **meta, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)
