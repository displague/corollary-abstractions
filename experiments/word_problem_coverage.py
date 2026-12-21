"""Audit question wording and overlap in pinned training data, without reading answers."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data_sources"
REPORT = ROOT / "experiments" / "results" / "word_problem_coverage.json"
GOEDEL = "hf-goedel-pset-v1"
GSM = "hf-openai-gsm8k"

# RE2 expressions. These count strings, never classify intentions or solve prompts.
TIME = r"(?:minute|hour|day|week|month|year)"
NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
CUES = {
    "rate": rf"\b(?:(?:per|a|an|each|every)\s+{TIME}|hourly|daily|weekly|monthly|yearly|mph)\b",
    "duration": rf"\b{NUMBER}\s+{TIME}s?\b",
    "half": r"\b(?:half|halves|1/2)\b|½",
    "correction": r"\b(?:scratch that|i meant|i mean|make that|never mind|actually)\b",
    "mile": r"\bmiles?\b",
    "day": r"\bdays?\b",
}
COMBINATIONS = {
    "mile_and_day": ("mile", "day"),
    "rate_and_duration": ("rate", "duration"),
    "rate_duration_half": ("rate", "duration", "half"),
    "rate_duration_correction": ("rate", "duration", "correction"),
}


def verify(path, pin):
    if path.stat().st_size != pin["size_bytes"]:
        raise ValueError(f"Size mismatch for {path.name}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != pin["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {path.name}")


def audit(source, paths, sample_ids=None):
    """Keep digests across batches and shards. Do not retain prompts or answers."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    goedel = source["id"] == GOEDEL
    field = "informal_statement" if goedel else "question"
    columns = [field, "problem_id"] if goedel else [field]
    seen = set()
    rows = blank = 0
    pending = set(sample_ids or ())
    counts = {key: Counter() for key in ("by_row", "by_unique_text")}
    for path, pin in zip(paths, source["files"], strict=True):
        verify(path, pin)
        parquet = pq.ParquetFile(path)
        if parquet.metadata.num_rows != pin["row_count"]:
            raise ValueError(f"Row count mismatch for {path.name}")
        for batch in parquet.iter_batches(columns=columns, batch_size=16384, use_threads=False):
            texts = batch.column(field)
            rows += len(texts)
            fresh = []
            ids = batch.column("problem_id").to_pylist() if pending else None
            for index, text in enumerate(texts.to_pylist()):
                if not text or not text.strip():
                    fresh.append(False)
                    blank += 1
                    continue
                if ids is not None:
                    pending.discard(ids[index])
                digest = hashlib.sha256(text.encode("utf-8")).digest()
                fresh.append(digest not in seen)
                seen.add(digest)
            unique = pa.array(fresh)
            flags = {
                key: pc.match_substring_regex(texts, pattern, ignore_case=True)
                for key, pattern in CUES.items()
            }
            for key, (first, *others) in COMBINATIONS.items():
                mask = flags[first]
                for other in others:
                    mask = pc.and_(mask, flags[other])
                flags[key] = mask
            for key, flag in flags.items():
                counts["by_row"][key] += pc.sum(flag).as_py() or 0
                counts["by_unique_text"][key] += pc.sum(pc.and_(flag, unique)).as_py() or 0

    result = {
        "revision": source["hf_revision"],
        "field": field,
        "rows": rows,
        "blank_or_null": blank,
        "unique_nonblank": len(seen),
        "repeated_nonblank_rows": rows - blank - len(seen),
        **counts,
    }
    if sample_ids is not None:
        result["derived_sample_ids"] = len(sample_ids)
        result["derived_ids_with_nonblank_text"] = len(sample_ids) - len(pending)
    return result, seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goedel-dir", type=Path, default=SOURCES / "archives/goedel-pset")
    parser.add_argument("--gsm8k-train", type=Path, help="Optional pinned main training parquet")
    parser.add_argument("--write", action="store_true", help="Refresh the complete aggregate report")
    args = parser.parse_args()
    if args.write and args.gsm8k_train is None:
        parser.error("--write requires --gsm8k-train")
    manifest = json.loads((SOURCES / "manifest.json").read_bytes())
    pins = {s["id"]: s for s in manifest["sources"]}
    sample = json.loads((SOURCES / "derived/goedel_pset/sample.json").read_bytes())
    ids = {record["name"] for record in sample["statements"]}
    paths = [args.goedel_dir / f["filename"] for f in pins[GOEDEL]["files"]]
    report = {
        "scope": "Training text only. Case-insensitive keyword counts, not semantic labels.",
        "deduplication": "SHA-256 of unmodified nonblank UTF-8 text",
        "heuristics": CUES,
        "all_required": COMBINATIONS,
    }
    report[GOEDEL], seen = audit(pins[GOEDEL], paths, ids)
    if args.gsm8k_train is not None:
        report[GSM], questions = audit(pins[GSM], [args.gsm8k_train])
        report["shared_unique_texts"] = len(questions & seen)
    rendered = json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True)
    if args.write:
        REPORT.write_bytes((rendered + "\n").encode("utf-8"))
    else:
        print(rendered)


if __name__ == "__main__":
    main()
