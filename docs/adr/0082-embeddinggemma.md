# 0082 — Does a larger encoder pay for itself?

## Before measuring EmbeddingGemma 2

[ADR 0081](0081-dictionary-search.md) already opened all 24 reference
questions and 12 paired direction probes. Reuse those questions and the
same 262 entries, sorted IDs, exact vector scan and label definitions.
Compare frozen encoders with no fitting or query edits. This is a
diagnostic replay, unsuitable for promotion on its own. The first ID
alone hit one target. BM25 gave 6 first, 9 in five, 24 ties on direction.
MiniLM gave 15 first, 22 in five, 5/24 correct directions and 0/12 fully
correct pairs. Recheck this control with the new software environment.

Test Google's [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2)
using its text path only. Apply the published Document and SearchQuery
prefixes for retrieval and SentenceSimilarity on both sides of the
direction check. Retain the full 768 outputs and independently score
the 512, 256 and 128 leading dimensions after L2 normalization. Use
float32 CPU inference with one Torch intra-op thread for both models.
Compare full index construction and warm single-query time through
ranking. Keep downloaded weights, active parameters and stored vector
bytes separate. Compute the smaller alternatives from the full outputs
without assuming savings in encoder cost.

Predict full-width Gemma will beat MiniLM on first place, match or
exceed 22 targets in five, solve at least one direction pair but
miss at least one other, and take longer per query. Expect 256
dimensions to retain at least 20 targets in five. Compare exactly
the same targets solved and lost, including any gains from truncation.
No automatic routing, new chat rules or verification changes.

## Results on 2026-12-22

**Keep MiniLM as the research baseline.** The [full comparison](../../experiments/results/gemma_search.json)
records each surviving and lost target, every rank, every direction
margin and each query time. Neither encoder met the direction test.

| Encoder | Vector dimensions | First / 24 | In five / 24 | Direction / 24 | Both orders / 12 | Index bytes |
|---|---:|---:|---:|---:|---:|---:|
| MiniLM | 384 | 15 | 22 | 5 | 0 | 402,432 |
| EmbeddingGemma 2 | 768 | 17 | 21 | 2 | 0 | 804,864 |
| EmbeddingGemma 2 | 512 | 17 | 21 | 3 | 0 | 536,576 |
| EmbeddingGemma 2 | 256 | 17 | 21 | 3 | 0 | 268,288 |
| EmbeddingGemma 2 | 128 | 15 | 22 | 4 | 0 | 134,144 |

Full-width Gemma met the first-place prediction. It gained kinetic
energy and two number theory questions and lost the quadratic formula.
**Two predictions failed.** It lost the complete graph question
from the top five and added none. It also failed every complete
direction pair, including both orders of the warning example.
The 256-dimensional version met the prediction of at least twenty
in five. The smallest index regained the chain rule over MiniLM
and lost the irrationality of the square root of a prime. Equal
totals can hide different failures. MiniLM reproduced the original
winning IDs, target ranks and aggregate direction scores.

| CPU measurement | MiniLM | EmbeddingGemma 2 |
|---|---:|---:|
| Model file | 90,868,376 B | 1,488,915,288 B |
| Loaded parameters | 22,713,216 | 271,002,624 |
| Loaded parameter bytes | 90,852,864 | 1,084,010,496 |
| Tokenizer and model load | 0.74 s | 3.06 s |
| Index build | 7.67 s | 98.08 s |
| Median query | 10.48 ms | 106.73 ms |
| 95th percentile query | 12.95 ms | 121.42 ms |

The latency prediction held. On this Core Ultra 9 275HX the median
full-width Gemma lookup took 10.2 times as long. These are single-run
observations with MiniLM first. Tokenizer threads were unconstrained.
The parameter bytes exclude activations and other process memory.
No hosted inference was used. Shorter vectors reduced storage and
the number of products per scan. Each came from the same full-width
inference. Only native-width queries were timed.

The tests compare complete configurations, including Gemma's task
prefixes. A larger training corpus, model size, or the prefixes
could each affect rankings. We cannot identify which caused the
differences. This measures lookup on a small, previously seen set.
It supplies no general grammar or end-to-end chat accuracy result.
Prioritize a role-aware check on the candidates and a fresh test
with missing and conflicting evidence before promoting either.

## GPU follow-up registered after the CPU results

Use both pinned models in the same order on the RTX 5080 Laptop GPU.
Keep float32 and disable TensorFloat-32. Include host tokenization,
transfer, device execution and ranking. Synchronize the device at
timing boundaries. Keep batch one for queries and groups of 16 for
index construction. Measure both native widths and recompute all
smaller Gemma rankings without separate timing. Expect the same
native top-one and top-five totals and no complete role pairs.
Predict lower median latency than on CPU for Gemma, higher for
Gemma than for MiniLM on GPU. Do not replace the CPU run.

The first GPU run had two MiniLM lookups above 200 ms. Repeat
the same command in another process. Predict fewer such lookups
after the first run. Keep both observations.

### GPU results

The [first GPU run](../../experiments/results/gemma_gpu.json)
and a second process gave the same target ranks and winners as the
CPU at every width. Direction margins differed slightly from the
CPU, with unchanged counts. Both GPU runs matched even on margins.
All accuracy and median latency predictions held.

| GPU, synchronized FP32 | Build | Median query | p95 query | Slowest query |
|---|---:|---:|---:|---:|
| MiniLM, first run | 12.84 s | 2.95 ms | 202.87 ms | 1,093.79 ms |
| Gemma, first run | 10.42 s | 28.48 ms | 31.30 ms | 104.99 ms |
| MiniLM, repeat | 4.45 s | 2.92 ms | 91.28 ms | 151.90 ms |
| Gemma, repeat | 1.48 s | 29.15 ms | 33.43 ms | 1,121.28 ms |

The repeat met the MiniLM prediction with zero queries over 200 ms.
Gemma's first query instead took over one second. The 95th percentile
of 24 observations is the second slowest and excludes this delay.
These timings include first use at batch one. Build and tail costs
varied widely, so avoid treating the medians as latency guarantees.
To repeat, run this twice, choosing a new filename the second time.

```powershell
python -m experiments.gemma_search --cuda --output comparison-gpu.json
```

## Reproduce

Use Python 3.12, Torch 2.10.0, Transformers 5.20.0, Hugging Face Hub
1.33.0, Tokenizers 0.23.3 and Safetensors 0.8.0. The [runner](../../experiments/gemma_search.py)
uses Transformers directly with local weights. The public
[Google snapshot](https://huggingface.co/google/embeddinggemma-2/tree/f9972ac22e696a105c482202646979e33e4b5a1e)
ships the text, image and audio weights together. Downloading the
single safetensors file is required even when omitting the image
and audio modules at load. The first command fetches and checks the
pinned files for both models. Measurement uses the cache and blocks
socket connections. The output path must be new.

```powershell
python -m experiments.gemma_search --fetch
python -m experiments.gemma_search --output comparison.json
```

Use masked mean pooling including the prompt, then L2 normalization
as specified in the [pooling configuration](https://huggingface.co/google/embeddinggemma-2/blob/f9972ac22e696a105c482202646979e33e4b5a1e/1_Pooling/config.json)
and [model card](https://huggingface.co/google/embeddinggemma-2#best-practices).
The shared 256-token limit accommodated all documents. Longest
inputs to the index were 169 tokens for MiniLM and 173 for Gemma.
Encode documents in groups of 16 and questions one at a time.
Timings exclude setup, model loading and disk I/O. Index construction
includes the first forward pass. Each lookup includes tokenization,
embedding, normalization, the full dot-product scan and sorting.
