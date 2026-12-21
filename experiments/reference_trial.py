"""Score fixed conversations on CPU. Keep every proposal, including abstentions."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import torch

from dialogue import Chat
from reference_chat import References, utterances
from reference_reader import (BASIC, DIRECTORY, SEEDS, SUBJECTS, SCOPES, LIMIT, WIDTH, Reading,
                              agree, encode, load, read, tensorize, words)
from reference_stories import stories

CASES = DIRECTORY.parent / "reference_cases.json"
REPORT = DIRECTORY.parent / "reference_trial.json"


def gold(row):
    i = row["index"]
    if type(i) is not int or not -1 <= i < len(row["history"]):
        raise ValueError("Invalid reference address")
    if i < 0:
        if row["subject"] is not None or row["scope"] is not None:
            raise ValueError("Unexpected negative labels")
        return None
    if row["subject"] not in SUBJECTS or row["scope"] not in SCOPES:
        raise ValueError("Unknown participant or scope")
    return Reading(i, row["subject"], row["scope"])


def match(row, vocab):
    """Training inverse document frequency with most recent tie break."""
    query = set(words(row["query"]))
    score, choice = max((sum(vocab.get(w, (1, 1.))[1]**2 for w in sorted(query & set(words(line)))),
                         i) for i, (_, line) in enumerate(row["history"]))
    return choice if score > 0 else -1


def metrics(rows, predictions, *, paired=False, oracle=None):
    if paired and (len(rows) % 2 or any(a["query"] != b["query"] or gold(a) == gold(b)
                                        for a, b in zip(rows[::2], rows[1::2]))):
        raise ValueError("Contrast pairs must change the answer while keeping the question")
    score = dict(positive=0, negative=0, selected=0, address=0, speaker=0, exact=0,
                 wrong_proposals=0, false_alarm=0, speaker_differs=0, different_exact=0)
    if oracle is not None:
        if len(oracle) != len(rows):
            raise ValueError("Missing oracle reads")
        score.update(subject_given_source=0, scope_given_source=0, different_subject=0,
                     third=0, third_subject=0, imagined=0, imagined_as_reported=0)
    exact = []
    for j, (row, proposal) in enumerate(zip(rows, predictions, strict=True)):
        label = gold(row)
        exact.append(proposal == label)
        if label is None:
            score["negative"] += 1
            score["false_alarm"] += proposal is not None
            continue
        score["positive"] += 1
        score["selected"] += proposal is not None
        score["address"] += proposal is not None and proposal.index == label.index
        if proposal is not None:
            score["speaker"] += row["history"][proposal.index][0] == row["history"][label.index][0]
        score["exact"] += proposal == label
        score["wrong_proposals"] += proposal is not None and proposal != label
        different = row["history"][label.index][0] != label.subject
        score["speaker_differs"] += different
        score["different_exact"] += different and proposal == label
        if oracle is not None:
            given = oracle[j]
            if given is None or given.index != label.index:
                raise ValueError("Gold source required for attribute probes")
            right = given.subject == label.subject
            score["subject_given_source"] += right
            score["scope_given_source"] += given.scope == label.scope
            score["different_subject"] += different and right
            score["third"] += label.subject == "third"
            score["third_subject"] += label.subject == "third" and right
            score["imagined"] += label.scope == "hypothetical"
            score["imagined_as_reported"] += label.scope == "hypothetical" and given.scope == "reported"
    if paired:
        score["pairs"] = [a and b for a, b in zip(exact[::2], exact[1::2])]
        score["both"] = sum(score["pairs"])
    score["predictions"] = [asdict(p) if p else None for p in predictions]
    return score


def score_group(rows, models, *, paired=False):
    if not rows or any(not 1 <= len(r["history"]) <= LIMIT for r in rows):
        raise ValueError("Conversation outside history budget")
    out = {}
    def record(name, guesses, oracle=None):
        out[name] = metrics(rows, guesses, paired=paired, oracle=oracle)

    def baseline(row, i):
        return None if i < 0 else Reading(i, row["history"][i][0], "reported")

    vocab = models["varied"][0].vocab
    matches = [match(r, vocab) for r in rows]
    defaults = [baseline(r, r["index"]) for r in rows]
    record("cleared", [None]*len(rows))
    record("latest", [baseline(r, len(r["history"])-1) for r in rows], defaults)
    record("overlap", [baseline(r, i) for r, i in zip(rows, matches)], defaults)
    for name, flags in (("basic", {}), ("varied", {}), ("no_channel", {"hide_channel": True}),
                        ("unordered", {"unordered": True})):
        readers = models["basic" if name == "basic" else "varied"]
        batch = tensorize([encode(r["history"], r["query"], readers[0].vocab, **flags) for r in rows])
        reps = []
        for seed, model in zip(SEEDS, readers, strict=True):
            y = model.infer(batch)
            reps.append(y)
            oracle = [read(x, r["index"]) for x, r in zip(y, rows)]
            record(f"{name}-{seed}", [read(x) for x in y], oracle)
            if name == "varied":
                record(f"hybrid-{seed}", [read(x, i) for x, i in zip(y, matches)])
        record(name + "-agreement", [agree(list(p)) for p in zip(*reps, strict=True)])
    return out


def live(scripts, directory=DIRECTORY):
    cases, transcript, displayed = [], [], []
    for row in scripts:
        chat = Chat(compare=True, local=False)
        chat.references = References(directory.parent, directory.name)
        turns = row["turns"]
        if not 3 <= len(turns) <= 5 or not -1 <= row["index"] < len(turns)-1:
            raise ValueError("Invalid user script")
        replies = [chat.reply(q) for q in turns[:-1]]
        history = utterances(chat.recent)
        if [line for who, line in history if who == "user"] != turns[:-1]:
            raise ValueError("User turn unavailable, check reset or truncation")
        replies.append(chat.reply(turns[-1]))
        displayed.append(chat.references.last)
        transcript.append(replies)
        cases.append(dict(index=2*row["index"] if row["index"] >= 0 else -1,
                          subject=row["subject"], scope=row["scope"],
                          history=history, query=turns[-1]))
    return cases, transcript, displayed


def overlap(train, rows):
    phrases, questions, conversations = set(), set(), set()
    for scene in train:
        history = tuple((who, words(line)) for who, line in scene.history)
        query = words(scene.query)
        phrases.update(t for _, t in history)
        questions.add(query)
        conversations.add((history, query))
    return {
        "queries": sum(words(r["query"]) in questions for r in rows),
        "sources": sum(words(r["history"][r["index"]][1]) in phrases for r in rows if gold(r)),
        "histories_with_query": sum(
            (tuple((who, words(line)) for who, line in r["history"]), words(r["query"])) in conversations
            for r in rows),
    }


def run(cases):
    for name, size, negatives in (("a", 20, 4), ("b", 24, 0), ("c", 20, 8)):
        if len(cases[name]) != size or sum(r["index"] == -1 for r in cases[name]) != negatives:
            raise ValueError(f"Unexpected sample size or class balance in {name}")
        if name != "c":
            for row in cases[name]:
                if any(who != SUBJECTS[i % 2] for i, (who, _) in enumerate(row["history"])):
                    raise ValueError(f"Unexpected channel order in {name}")
    models, hashes, parameters = {}, {}, {}
    for name, path in (("basic", BASIC), ("varied", DIRECTORY)):
        models[name] = [load(path, seed) for seed in SEEDS]
        parameters[name] = sum(p.numel() for p in models[name][0].parameters())
        for seed in SEEDS:
            file = path / f"reference-{seed}.pt"
            hashes[file.relative_to(DIRECTORY.parent).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network connection")), \
            patch("local_dialogue.request", side_effect=AssertionError("Unexpected model call")):
        c, transcripts, displayed = live(cases["c"])
    result = {"parameters": parameters, "hashes": hashes, "transcripts": transcripts, "overlap": {}}
    for name, rows in [("a", cases["a"]), ("b", cases["b"]), ("c", c)]:
        result[name] = score_group(rows, models, paired=name == "b")
    result["c"]["displayed"] = metrics(c, displayed)
    result["oversize"] = {
        name: sum(any(len(words(line, WIDTH+1)) > WIDTH
                      for _, line in (*row["history"], ("user", row["query"]))) for row in rows)
        for name, rows in (("a", cases["a"]), ("b", cases["b"]), ("c", c))}
    # Isolate requests about who spoke. Competing claims on the same
    # topic are authored by opposite speakers. Always generate fresh rows.
    probes = [r for r in stories(1200, 2048, varied=True) if r.speaker in (0, 1)]
    result["speaker_probe"] = {"total": len(probes)}
    for hide in (False, True):
        batch = tensorize([encode(r.history, r.query, models["varied"][0].vocab, hide_channel=hide)
                           for r in probes])
        result["speaker_probe"]["hidden" if hide else "visible"] = [
            sum(y[0] == r.index for y, r in zip(m.infer(batch), probes, strict=True))
            for m in models["varied"]]
    for arm in models:
        result["overlap"][arm] = overlap(stories(varied=arm == "varied"), cases["a"]+cases["b"]+c)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    flags = ap.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = ap.parse_args()
    torch.set_num_threads(1)
    report = run(json.loads(CASES.read_bytes()))
    for name in ("a", "b", "c"):
        for k, r in report[name].items():
            print(name, k, "address", r["address"], "complete", r["exact"],
                  "wrong", r["wrong_proposals"], "negatives triggered", r["false_alarm"])
    text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        REPORT.write_bytes(text.encode())
    if args.check and text != REPORT.read_text(encoding="utf-8"):
        raise SystemExit("Scores, transcripts or checkpoints differ")


if __name__ == "__main__":
    main()
