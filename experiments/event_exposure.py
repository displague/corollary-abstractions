"""Exposure to wording, features and paired encodings. No raw archive text is saved."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from event_followup import pairs as second
from event_capture import pairs as first
import event_reader as model
from event_roles import tokens, quantity_sentence


def report(arm, data):
    fit = model.fit
    vocab = model.load(arm)[0].vocab
    rows = fit.examples(arm)
    manifest = json.loads((model.BASE/"event_fit.json").read_bytes())[arm]
    if sha256(json.dumps(rows).encode()).hexdigest() != manifest["examples"]:
        raise ValueError("Changed training rows")
    raw = {words for words, _, _ in fit.generated()}
    if arm != "syntax":
        raw.update(words for words, _ in fit.mention_ewt.examples("train") if len(words) < 96)

    def ids(seq):
        return tuple(1 if fit.reader.number(w) is not None else vocab.get(w, 2) for w in seq)

    labels = defaultdict(set)
    for seq, y, tags in rows:
        labels[ids(seq)].add((y, tuple(tags)))
    result = dict(unique=len(labels), conflicts=sum(len(z) > 1 for z in labels.values()))
    for key, pairs in data.items():
        summary = {}
        for n, scope in ((0, "source"), (0, "scoped_source"), (1, "query")):
            mode = "query" if n else "source"
            examples = [tokens(pair[n]) for pair in pairs]
            if scope == "scoped_source":
                examples = [words[slice(*quantity_sentence(words))] for words in examples]
            inputs = [ids(fit.prepare(words, mode, vocab, arm == "lower")) for words in examples]
            summary[scope] = dict(total=len(examples), distinct=len(set(examples)), features=len(set(inputs)),
                                  verbatim=sum(w in raw for w in examples),
                                  seen=sum(k in labels for k in inputs))
        summary["identical_pair_inputs"] = sum(
            ids(fit.prepare(tokens(a[1]), "query", vocab, arm == "lower"))
            == ids(fit.prepare(tokens(b[1]), "query", vocab, arm == "lower"))
            for a, b in zip(pairs[::2], pairs[1::2], strict=True))
        result[key] = summary
    return result


if __name__ == "__main__":
    data = {"first": first(), "second": second()}
    print(json.dumps({k: report(k, data) for k in model.fit.ARMS}, sort_keys=True, indent=2))
