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
