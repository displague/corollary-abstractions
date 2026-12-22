# 0081 — Can a small encoder find the right reference?

## Before retrieval

Two independent AI writers chose twelve science and twelve math
questions from the authored reference collection. Each nominated one
statement. These are deliberately indirect paraphrases with the target
known to the writer. Some could have other valid references. Freeze
all 24 as supplied before seeing any rankings. Use the whole existing
chat library. No training, prompting, hand-assigned aliases or edits
to the retrieval results. No chat integration on this evidence.

Compare direct lookup of the whole question, BM25 (k1=1.2, b=.75),
[all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
(mean pooled, normalized, 256 tokens), and reciprocal rank fusion
of both top-ten lists (constant 60). Index the exact same text
including the local statement ID. Break ties by sorted ID.
Rank one query at a time on one CPU thread. Measure lookup plus
ranking after build, including tokenization. Report ranks one
and five and retain the winning ID and target rank for each query.
Try a first-ID control and exact IDs as positive controls.
Predict no full question matches an exact key. Expect at least
12/24 dense top-five hits and more than BM25. Expect fusion to
equal or exceed the better method at rank five.

Separately, match two passive paraphrases with two active records
differing only in who did what to whom. Use twelve verbs and both
name orders with the same two names. Require both orders strictly
right. Count ties separately. Expect BM25 to tie on every case,
and dense retrieval to miss at least one pair. This tests a known
weakness of unordered features with controlled alternatives.
Neither rank nor cosine similarity verifies entailment.

Keep source text in the original corpus. Fetch only the six pinned
model and tokenizer files if needed. Queries and index stay local.

## Results on 2026-12-22

| Method | Target first / 24 | Target in five / 24 | Median lookup |
|---|---:|---:|---:|
| Exact full question | 0 | 0 | 0.008 ms |
| BM25 | 6 | 9 | 0.18 ms |
| MiniLM | 15 | 22 | 8.32 ms |
| Rank fusion | 10 | 20 | 8.52 ms |

All 262 exact IDs resolved. Always choosing the first ID gave one
hit in 24. The predictions for exact and dense retrieval held.
**Fusion failed its prediction.** It dropped two top-five hits
on net. Asking how much fencing a garden needs put the perimeter
entry first with MiniLM and 121st with BM25. The round tabletop
question ranked square area first and the intended circle entry
second with MiniLM. See [all ranks and signed score differences](../../experiments/results/dictionary_search.json).

BM25 tied on all 24 direction queries. MiniLM chose correctly
5/24 times, with no ties. Neither got both directions right on
any of 12 verbs. Both predictions held. “Molly was warned by Alan”
ranked “Molly warned Alan” higher than “Alan warned Molly”.
The two candidate scores differed by only 0.0046. This small
designed test reuses names and a syntactic construction. It
demonstrates an error mode, not its frequency in conversation.
The [24 questions](../../experiments/dictionary_probes.py) test
retrieval only. A relevant entry need not suffice to answer one.

The exact vector scan needed 402,432 bytes for 262 × 384 float32
values. The encoder file is 90,868,376 bytes. Keep those costs
distinct from the size of the tiny reasoning core. With the
model loaded, building the dense index took 7.14 seconds against
5.77 ms for BM25. The first run shared the machine with a separate
GPU experiment. An isolated repeat produced identical rankings
and margins, a 6.99 second build and 8.02 ms median dense lookup.
Torch intra-op threads were set to one on a Core Ultra 9 275HX.
Tokenizer threading was unconstrained. No vector service or
generative model was used. No source text was sent externally.

## Reproduce

Use Python 3.12 with Torch 2.10 and Transformers 5.2. The first
command fetches only named, digest-checked assets from the pinned
[encoder revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41).
The second uses the cache and rejects network connections during
inference. The loader reports an unused `embeddings.position_ids`
buffer. It reports no missing weights.

```powershell
python -m experiments.dictionary_search --fetch
python -m experiments.dictionary_search --output replay.json
```

Next test disambiguation with missing information, contradictory
sources and corrections. See [context and replacement criteria](../DESIGN-context-and-successors.md).
