# Do contextual embeddings help select the right quantities?

[The first reader](../docs/adr/0106-quantity-links.md) represents
each number by a local neural state. The [screened English sample](ROLE-SOURCES.md)
helped public scores but a strict linked fit still missed every
signed pair in the replication. Replace the learned sentence
representation in a separate diagnostic. Give a deterministic
ridge readout either local words or features from the
[pinned MiniLM](../docs/adr/0081-dictionary-search.md). Report all
encoder and fit costs. A frozen language encoder is an external
model, including at inference.

## Before seeing the third author's requests

Use exactly the stricter 7,204 training rows. Compute one example
per ascending candidate pair. Predict one of add, product, either
order of difference, either order of quotient, or neither. Weight
each problem equally. For MISSING no pair is selected. Take the
best legal class margin over neither. A nonpositive margin means
MISSING. Invalid execution returns no value. No substitutions,
domain routing, word lists or public labels. Fit with fixed ridge
penalty 0.1. The solution is deterministic. No selection of seeds
or optimizer. No generator or online training.

- Use exact hashed word and bigram counts, both pooled and local
  to each mention, as the inexpensive comparison.
- Compare normalized MiniLM pooled features plus pair positions
  with the same representation plus the contextual states at the
  two masked literal tokens. Retain a contextual comparison that
  hides question words while preserving the number slots.
- Run an identical model on every raw question. Repeat the 1,000
  public inputs and earlier independent pairs. Only the new writer's
  40 pairs are a new test. Check overlap against the fit after the
  freeze. Report latency for individual CPU calls after setup,
  coverage, unsupported numbers, missing decisions and full pairs.
  A reference with the same signed-number instructions uses a GPU.

Expect contextual states to increase the number of exactly bound
programs over pooled MiniLM and improve on the 192 public answers
from the older strict linked neural readers. Expect a lower score
with the question hidden, at least two new complete signed pairs
and at least one wrong number on an unanswerable request. Expect
the lexical baseline to be faster. Predict no method beats the
earlier 505 numeric prompt. Require a gain over both the reference
and cheaper controls before crediting the encoder.
