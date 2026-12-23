"""Train on authored conversation turns, earlier portions and pinned GSM8K questions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch

import deferred_reader as reader
import mention_ewt
import portion_fit as prior
import word_problem_coverage as corpus

HERE = Path(__file__).resolve().parent
ROOT = HERE/"results"
LESSONS = HERE/"deferred_lessons.json"
NAMES = ("Qivor", "Drelvi", "Nopren", "Greldu")
UNITS = ("boxes beads shoes books parcels parts pages glims fees cakes dots credits cups plants "
         "rods seeds panels cones weights sizes grams hours months wheels letters notes pins keys "
         "sails pens pounds meters things people").split()


def key(line, who):
    if who in reader.OWNERS or who in ("term", "other"):
        return who
    return reader.SLOTS[line.names.index(who.casefold())]


def label(line, action, roles=(), units=()):
    if action.startswith("ask:"):
        action = "ask:"+key(line, action[4:])
    tags = [-100]*reader.WIDTH
    if action in ("pair", "replace_pair") or action.startswith("ask:"):
        for i, word in enumerate(line.words):
            tags[i] = reader.TAGS.index("unit" if word in units else "other")
    for n, role in zip(line.numbers, roles, strict=True):
        tags[n.index] = reader.TAGS.index(key(line, role))
    return line, reader.ACTIONS.index(action), tags


def new_turns(rng):
    for kind, template in json.loads(LESSONS.read_bytes()):
        for j in range(18):
            x, y = rng.sample(UNITS, 2)
            a, b = rng.sample(NAMES, 2)
            m, n, k = map(str, rng.sample(range(2, 60), 3))
            raw = template.format(x=x, y=y, a=a, b=b, m=m, n=n, k=k, me="me", my="my",
                                  us="we", our="our", speaker="I")
            raw = raw[0].upper()+raw[1:]
            active = kind not in ("pair", "skip") or kind == "skip" and j % 2
            line = reader.scan(raw, (x, y) if active else ())
            if line is None:
                continue
            owner = a if "{a}" in template else (
                "user" if any(t in template for t in ("{me}", "{my}", "{speaker}")) else "group")
            if kind in ("pair", "replace_pair"):
                mapping = {int(m): "term", int(n): "term"}
            elif kind in ("hold", "revise"):
                mapping = {int(m): owner, int(n): b}
            else:
                mapping = {}
            roles = [mapping.get(z.value, "other") if line.words[z.index].isdecimal()
                     else "other" for z in line.numbers]
            action = "ask:"+owner if kind == "ask" else kind
            yield label(line, action, roles, (x, y))


def earlier(rng):
    import people_lessons
    import portion_lessons
    for source in (people_lessons, portion_lessons):
        rows = list(source.lessons())
        rng.shuffle(rows)
        for text, x, y, action, links in rows[:1800]:
            line = reader.scan(text, (x, y))
            if not line or len(links) != len(line.numbers):
                continue
            if action == "allocate":
                kind = "hold"
            elif action.startswith("ask:"):
                kind = action
            elif action in ("ask_whole", "ask_assistant", "ask_user"):
                kind = "ask:"+action[4:].replace("whole", "group")
            elif action in ("unclear", "pass"):
                kind = "skip"
            else:
                continue
            roles = [x if x != "ignore" and kind == "hold" else "other" for x in links]
            yield label(line, kind, roles, (y,))


def questions():
    # Only the question column. Complete problems are handled by other readers.
    import pyarrow.parquet as pq
    manifest = json.loads((corpus.SOURCES/"manifest.json").read_bytes())
    group = next(s for s in manifest["sources"] if s["id"] == corpus.GSM)
    pin, = [p for p in group["files"] if p["filename"].startswith("main/train-")]
    path = corpus.ROOT/manifest["archive_dir"]/group["archive_subdir"]/pin["filename"]
    corpus.verify(path, pin)
    parquet = pq.ParquetFile(path)
    if parquet.metadata.num_rows != pin["row_count"]:
        raise ValueError("Incomplete training shard")
    result = []
    for batch in parquet.iter_batches(columns=["question"]):
        for raw in batch.column(0).to_pylist():
            line = reader.scan(raw)
            if line and len(line.numbers) >= 2:
                result.append(label(line, "skip", ["other"]*len(line.numbers)))
            if len(result) == 600:
                return result, pin["sha256"]
    raise ValueError("Not enough usable training questions")


def material(context=False):
    rng = Random(155)
    new = list(new_turns(rng))
    old = list(earlier(rng))
    gsm, pin = questions()
    rows = new+old+gsm
    counts = Counter(t for line, _, _ in rows for t in line.tokens)
    # Retain the earlier trainer's two reserved symbols for compatible masking.
    counts.update({"<source>": 3, "<output>": 3})
    vocab = {t: i for i, t in enumerate(sorted(t for t in counts if counts[t] >= 3), 2)}
    if context:
        from deferred_context import expand
        rows = list(expand(rows, UNITS, NAMES, label))
    ids, kinds, tags = zip(*((reader.encode(line, vocab), action, tags)
                             for line, action, tags in rows))
    tensors = tuple(map(torch.tensor, (ids, kinds, tags)))
    evidence = dict(authored=len(new), prior=len(old), gsm=len(gsm), questions=pin,
                    lessons=prior.digest(json.loads(LESSONS.read_bytes())),
                    ewt=mention_ewt.PINS["train"], common=prior.digest(sorted(reader.common())),
                    english=prior.digest(sorted(reader.english())), labels=prior.digest(
                        (reader.ACTIONS, reader.TAGS)), training=prior.digest((ids, kinds, tags)),
                    actions=Counter(reader.ACTIONS[i] for i in kinds))
    if context:
        evidence["augmented"] = len(rows)-len(new)-len(old)-len(gsm)
    return vocab, tensors, evidence


def train(folder, context=False):
    start = perf_counter()
    vocab, rows, training = material(context)
    folder.mkdir(parents=True, exist_ok=False)
    record = dict(training=training, vocab=prior.digest(vocab), words=len(vocab),
                  torch=str(torch.__version__), epochs=prior.EPOCHS, weights={})
    for seed in reader.SEEDS:
        t = perf_counter()
        model, initial = prior.train_model(rows, vocab, seed, reader=reader.Reader)
        name = f"pointer-{seed}"
        path = folder/(name+".pt")
        with path.open("xb") as stream:
            torch.save(dict(format=reader.FORMAT, arm="pointer", seed=seed, vocab=vocab,
                            state=model.state_dict()), stream)
        data = path.read_bytes()
        record["weights"][name] = dict(parameters=sum(p.numel() for p in model.parameters()),
                                       bytes=len(data), sha256=sha256(data).hexdigest(), initial=initial,
                                       seconds=round(perf_counter()-t, 5))
        print(name, file=sys.stderr, flush=True)
    return dict(**record, seconds=round(perf_counter()-start, 5))


def load(folder, record):
    spec = record["training"]
    if (spec["ewt"] != mention_ewt.PINS["train"]
            or spec["common"] != prior.digest(sorted(reader.common()))
            or spec["english"] != prior.digest(sorted(reader.english()))
            or spec["labels"] != prior.digest((reader.ACTIONS, reader.TAGS))):
        raise ValueError("Changed lexical inventory or model labels")
    models = prior.load(folder, record, arms=("pointer",), reader=reader.Reader, version=reader.FORMAT)
    return tuple(models["pointer-"+str(s)] for s in reader.SEEDS)


if __name__ == "__main__":
    from unittest.mock import patch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        import argparse
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("folder", type=Path)
        parser.add_argument("--context", action="store_true")
        args = parser.parse_args()
        print(json.dumps(train(args.folder, args.context), sort_keys=True, indent=2))
