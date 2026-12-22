"""ADR 0082. Compare frozen text encoders on the ADR 0081 local dictionary."""
import argparse
from functools import lru_cache
from hashlib import file_digest, sha256
import json
from math import ceil
import os
from pathlib import Path
import platform
from statistics import median
from time import perf_counter
from unittest.mock import patch

from . import dictionary_search as prior
from .dictionary_probes import SCIENCE, MATH, VERBS

GEMMA = "google/embeddinggemma-2"
REVISION = "f9972ac22e696a105c482202646979e33e4b5a1e"
FILES = {
    "1_Pooling/config.json": "8759bdf7c77efc7df7723f64856a593c8943b71ee38baf2a88771fbaf78438f9",
    "config.json": "b8f1e9931b57fbc054acdb445c41765d55b0074c58d145fa82839941ad1b5bb3",
    "config_sentence_transformers.json": "031e56a498d33c349ab489a21885bcfe25b4fcba841149dc99e1e90d4a7c28f5",
    "model.safetensors": "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    "tokenizer.json": "4d777ef5bdc1aa36227abdfb77c3e49e7b9c892d16e1b6bda41c393504828be4",
    "tokenizer.model": "e594c8a90eb08d8bda498ff4747977dc827ae0c3c56b5c0d41a605a22d02ef03",
    "tokenizer_config.json": "17bd5d6e9364ca49a534e1502076593317c298d4a663623091ed45388f004874",
}
PROBES = "ef09cf34ee8684647d1a7d8abcc9f208733f0e3f24d741ed1d2b48c289cc38d0"


def snapshot(model, revision, files, fetch):
    from huggingface_hub import snapshot_download
    root = Path(snapshot_download(model, revision=revision, token=False,
                                  local_files_only=not fetch, allow_patterns=list(files)))
    for name, digest in files.items():
        with (root/name).open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected digest for {model}/{name}")
    return root


def compare(rows, baseline, cutoff):
    wins, losses = [], []
    for key, row in rows.items():
        before = baseline["targets"][key]["dense"]["rank"] <= cutoff
        after = row["rank"] <= cutoff
        if after != before:
            (wins if after else losses).append(key)
    return dict(hits=sum(row["rank"] <= cutoff for row in rows.values()),
                gained=wins, lost=losses)


def measure(root, entries, baseline, gemma, device):
    import torch
    from transformers import AutoConfig, AutoModel, AutoTokenizer

    def now():
        if device == "cuda":
            torch.cuda.synchronize()
        return perf_counter()

    start = now()
    options = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(root, **options)
    config = AutoConfig.from_pretrained(root, **options)
    prompts = dict(Document="", SearchQuery="", SentenceSimilarity="")
    if gemma:
        config.vision_config = config.audio_config = None
        prompts = json.loads((root/"config_sentence_transformers.json").read_bytes())["prompts"]
        pooling = json.loads((root/"1_Pooling/config.json").read_bytes())
        if pooling != dict(embedding_dimension=768, pooling_mode="mean", include_prompt=True):
            raise ValueError("Unexpected pooling")
    model, info = AutoModel.from_pretrained(root, config=config, dtype=torch.float32,
                                            use_safetensors=True, output_loading_info=True, **options)
    model.to(device).eval()
    if any(info[k] for k in ("missing_keys", "mismatched_keys", "error_msgs")) or (
            set(info["unexpected_keys"]) - {"embeddings.position_ids"}):
        raise ValueError(info)
    loaded = now()

    def encode(texts, role):
        chunks = []
        for i in range(0, len(texts), 16):
            group = [prompts[role]+text for text in texts[i:i+16]]
            batch = tokenizer(group, padding=True, truncation=True,
                              max_length=256, return_tensors="pt").to(device)
            tokens = model(**batch).last_hidden_state
            mask = batch.attention_mask.unsqueeze(-1)
            chunks.append((tokens*mask).sum(1)/mask.sum(1))
        embeddings = torch.cat(chunks)
        if not torch.isfinite(embeddings).all() or not embeddings.norm(dim=1).all():
            raise ValueError("Invalid embeddings")
        return embeddings

    normalize = torch.nn.functional.normalize
    ids = sorted(entries)
    start_index = now()
    vectors = normalize(encode([entries[key] for key in ids], "Document"), dim=1)
    ready = now()
    if vectors.shape != (len(ids), 768 if gemma else 384):
        raise ValueError("Unexpected shape")

    # Time the full-width model including the query prefix, tokenization and ranking.
    elapsed, queries, orders = [], [], []
    for _, question in SCIENCE + MATH:
        t = now()
        vector = normalize(encode([question], "SearchQuery"), dim=1)[0]
        order = prior.rank((vectors @ vector).tolist())
        elapsed.append((now()-t)*1000)
        queries.append(vector)
        orders.append(order)

    @lru_cache(None)
    def similarity(pair):
        return encode(pair, "SentenceSimilarity")

    widths = {}
    for width in ((768, 512, 256, 128) if gemma else (384,)):
        if width != vectors.shape[1]:
            truncated = normalize(vectors[:, :width], dim=1)
            orders = [prior.rank((truncated @ normalize(q[:width], dim=0)).tolist()) for q in queries]
        rows = {key: dict(first=ids[order[0]], rank=order.index(ids.index(key))+1)
                for (key, _), order in zip(SCIENCE + MATH, orders, strict=True)}
        roles = prior.roles(lambda texts: normalize(similarity(tuple(texts))[:, :width], dim=1))
        margins = {verb: scores["dense"] for verb, scores in roles["margins"].items()}
        widths[str(width)] = dict(
            vector_bytes=len(ids)*width*vectors.element_size(),
            first=compare(rows, baseline, 1), five=compare(rows, baseline, 5), targets=rows,
            reversals=dict(**roles["dense"], margins=margins,
                           correct=sum(v > 0 for pair in margins.values() for v in pair)))
    return dict(model=GEMMA if gemma else prior.MODEL,
                revision=REVISION if gemma else prior.REVISION,
                parameters=sum(p.numel() for p in model.parameters()),
                parameter_bytes=sum(p.numel()*p.element_size() for p in model.parameters()),
                file_bytes=(root/"model.safetensors").stat().st_size, widths=widths,
                load_ms=(loaded-start)*1000, build_ms=(ready-start_index)*1000,
                median_ms=median(elapsed), p95_ms=sorted(elapsed)[ceil(.95*len(elapsed))-1],
                query_ms=elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Prepare pinned assets only")
    parser.add_argument("--output", type=Path, help="Save a new result file")
    parser.add_argument("--cuda", action="store_true", help="Run both encoders on the GPU")
    args = parser.parse_args()
    if args.fetch and (args.output or args.cuda):
        parser.error("Separate download from measurement")
    if not args.fetch:
        os.environ["HF_HUB_OFFLINE"] = "1"
    mini = snapshot(prior.MODEL, prior.REVISION, prior.FILES, args.fetch)
    gemma = snapshot(GEMMA, REVISION, FILES, args.fetch)
    if args.fetch:
        return

    import torch
    import transformers
    from .chat_library import _library
    torch.set_num_threads(1)
    device = "cuda" if args.cuda else "cpu"
    if args.cuda:
        torch.backends.cuda.matmul.fp32_precision = "ieee"
        torch.backends.cudnn.conv.fp32_precision = "ieee"
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        entries = _library()[0]
        baseline = json.loads((Path(__file__).parent/"results/dictionary_search.json").read_bytes())
        source = sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
        if source != baseline["source_sha256"] or sha256(json.dumps([SCIENCE, MATH, VERBS]).encode()).hexdigest() != PROBES:
            raise ValueError("Dictionary or probes differ from ADR 0081")
        result = dict(source_sha256=source, probes_sha256=PROBES, entries=len(entries),
                      python=platform.python_version(), torch=str(torch.__version__),
                      transformers=transformers.__version__, device=device, threads=1, dtype="float32")
        if args.cuda:
            result.update(gpu=torch.cuda.get_device_name(0), tf32=False)
        for name, path in (("minilm", mini), ("gemma", gemma)):
            r = result[name] = measure(path, entries, baseline, name == "gemma", device)
            print(name, r["parameters"], r["build_ms"], r["median_ms"], r["p95_ms"])
            for width, scores in r["widths"].items():
                role = scores["reversals"]
                print(width, scores["first"]["hits"], scores["five"]["hits"],
                      role["correct"], role["strict_pairs"], flush=True)
            if name == "minilm":
                control = r["widths"]["384"]
                if (control["targets"] != {k: v["dense"] for k, v in baseline["targets"].items()}
                        or control["reversals"]["strict_pairs"] != baseline["reversals"]["dense"]["strict_pairs"]
                        or control["reversals"]["correct"] != 5):
                    raise ValueError("MiniLM control changed")
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main()
