"""ADR 0081. Offline candidate retrieval only. Run as python -m experiments.dictionary_search."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import log
import os
from pathlib import Path
import re
from statistics import median
import sys
from time import perf_counter
from unittest.mock import patch

from .dictionary_probes import SCIENCE, MATH, VERBS

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
FILES = {
    "config.json": "953f9c0d463486b10a6871cc2fd59f223b2c70184f49815e7efbcab5d8908b41",
    "model.safetensors": "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db",
    "special_tokens_map.json": "303df45a03609e4ead04bc3dc1536d0ab19b5358db685b6f3da123d05ec200e3",
    "tokenizer_config.json": "acb92769e8195aabd29b7b2137a9e6d6e25c476a4f15aa4355c233426c61576b",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}


def tokens(text):
    return re.findall(r"[^\W_]+", text.casefold())


def bm25(texts):
    docs = [Counter(tokens(text)) for text in texts]
    n = len(docs)
    avg = sum(doc.total() for doc in docs)/n
    freq = Counter(term for doc in docs for term in doc)
    postings = {}
    for i, doc in enumerate(docs):
        k = 1.2*(.25 + .75*doc.total()/avg)
        for term, count in doc.items():
            weight = log((n + 1)/(freq[term] + .5))*count*2.2/(count + k)
            postings.setdefault(term, []).append((i, weight))

    def scores(query):
        values = [0.0]*n
        for term in dict.fromkeys(tokens(query)):
            for i, weight in postings.get(term, ()):
                values[i] += weight
        return values

    return scores


def rank(scores):
    # Stable order resolves equal scores by input ID.
    return sorted(range(len(scores)), key=scores.__getitem__, reverse=True)


def fused(first, second):
    weights = Counter()
    for ranking in (first, second):
        for position, i in enumerate(ranking[:10], start=1):
            weights[i] += 1/(60 + position)
    return sorted(weights, key=lambda i: (-weights[i], i))


def roles(encode):
    results = {}
    for verb in VERBS:
        people = [("Alan", "Molly"), ("Molly", "Alan")]
        active = [f"{a} {verb} {b}." for a, b in people]
        passive = [f"{b} was {verb} by {a}." for a, b in people]
        score = bm25(active)
        lexical = [score(q) for q in passive]
        dense = (encode(passive) @ encode(active).T).tolist()
        results[verb] = {key: [row[i]-row[1-i] for i, row in enumerate(scores)]
                         for key, scores in (("bm25", lexical), ("dense", dense))}
    return dict(margins=results, **{
        key: dict(strict_pairs=sum(min(r[key]) > 0 for r in results.values()),
                  ties=sum(r[key].count(0) for r in results.values()))
        for key in ("bm25", "dense")})


def evaluate(entries, resolve, encode):
    ids = sorted(entries)
    texts = [entries[key] for key in ids]
    if len(set(texts)) != len(ids) or not all(resolve(k) == entries[k] for k in ids):
        raise ValueError("Failed exact-ID control")
    start = perf_counter()
    lexical = bm25(texts)
    built = perf_counter()
    vectors = encode(texts)
    end = perf_counter()
    results = {}
    times = {key: [] for key in ("exact", "bm25", "dense", "fusion")}
    for group, questions in (("science", SCIENCE), ("math", MATH)):
        for target, q in questions:
            index = ids.index(target)
            if target in results:
                raise ValueError("Repeated target")
            t0 = perf_counter()
            exact = resolve(q)
            t1 = perf_counter()
            keyword = rank(lexical(q))
            t2 = perf_counter()
            dense = rank((vectors @ encode([q])[0]).tolist())
            t3 = perf_counter()
            hybrid = fused(keyword, dense)
            t4 = perf_counter()
            for key, cost in zip(times, (t1-t0, t2-t1, t3-t2, t4-t1), strict=True):
                times[key].append(cost*1000)
            row = dict(group=group, exact=exact == entries[target])
            for method, order in (("bm25", keyword), ("dense", dense), ("fusion", hybrid)):
                row[method] = dict(first=ids[order[0]],
                                   rank=order.index(index)+1 if index in order else None)
            results[target] = row
    metrics = {}
    for key in ("bm25", "dense", "fusion"):
        positions = [r[key]["rank"] for r in results.values()]
        metrics[key] = dict(first=positions.count(1), five=sum(i <= 5 for i in positions if i))
    return dict(entries=len(ids), exact_id_hits=len(ids), first_id=int(ids[0] in results),
                source_sha256=sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest(),
                build_ms=dict(bm25=(built-start)*1000, dense=(end-built)*1000),
                vector_bytes=vectors.numel()*vectors.element_size(),
                median_ms={k: median(v) for k, v in times.items()},
                exact=sum(r["exact"] for r in results.values()), metrics=metrics,
                targets=results, reversals=roles(encode))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Fetch and verify encoder files only")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.fetch and args.output:
        parser.error("Fetch and evaluate separately")
    if not args.fetch:
        os.environ["HF_HUB_OFFLINE"] = "1"
    from huggingface_hub import snapshot_download
    root = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=list(FILES),
                                  local_files_only=not args.fetch, token=False))
    for name, expected in FILES.items():
        if sha256((root/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected model file {name}")
    if args.fetch:
        return
    import torch
    import transformers
    from transformers import AutoModel, AutoTokenizer

    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True, trust_remote_code=False)
        model = AutoModel.from_pretrained(root, local_files_only=True, use_safetensors=True,
                                          trust_remote_code=False).eval()

        def encode(texts):
            chunks = []
            for i in range(0, len(texts), 16):
                batch = tokenizer(texts[i:i+16], padding=True, truncation=True, max_length=256,
                                  return_tensors="pt")
                vectors = model(**batch).last_hidden_state
                mask = batch.attention_mask.unsqueeze(-1)
                chunks.append((vectors*mask).sum(1)/mask.sum(1))
            return torch.nn.functional.normalize(torch.cat(chunks), dim=1)

        # Load the research modules after Transformers to avoid shadowing tokenizers.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import chat_library
        result = evaluate(chat_library._library()[0],
                          lambda q: chat_library._resolve(chat_library._key(q))[0], encode)
        result.update(model=MODEL, revision=REVISION, torch=str(torch.__version__),
                      transformers=transformers.__version__)
        print({k: v for k, v in result.items() if k not in ("targets", "reversals")})
        print({k: v for k, v in result["reversals"].items() if k != "margins"})
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, indent=2, sort_keys=True)
                out.write("\n")


if __name__ == "__main__":
    main()
