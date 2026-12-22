# 0086 — Can anonymous word links change an answer?

## Register before scoring

[The original exchange](0085-rust-operations.md) became impossible
to distinguish under a consistent name change. Test whether
preserving repetitions also helps select an answer. Keep the
six models frozen. Supply six independently authored pairs as a
small, inspectable working memory. Another author supplies twelve
fresh pairs, two opposing transfers in each, with questions about
one party then the other, varying direction and irrelevant numbers.
Use the same mention scanner. No named participants or verb lists
in the selector. No fitting, majority thresholds or search over
window size after opening results.

This specialist is explicitly handed the fact that the requested
quantity is the signed difference of two mentioned amounts.
Compare the frozen open-operation readers, the same readers
restricted to subtraction at inference, a fixed subtraction,
and a symbolic nearest demonstration. Score exact ordered indices
and both halves. Require the signed answer as well. Test exchanging
the account names. Compare at fixed supervision before comparing
any result across tasks.

For every ordered pair of candidate mentions, take the four
tokens before and after each and the last eight tokens. Use
token spelling in the two local windows and relative mention
order. Keep the question tail only for equality links. Compare
these sets with each support program by cosine on binary features.
Also test adding all cross-window equalities of nonnumeric
words using the anonymous IDs. Include a control with just
the number positions and relative order, and one with local
spelling plus repetition bits but no links. Use the best single
match, sorted by candidate indices then support order on ties.
Retain the source and tied choices. The evidence is the selected
demonstration. Neither its answer nor the question's partner
contributes to a score.

Predict the links complete at least two more pairs than the
spellings and bits, but miss at least one receiving or passive
pair. Expect a tie or decline in at least one distractor case
relative to fixed subtraction. Expect each unrestricted neural
fit to miss at least half of the pairs. Check whether unfamiliar
name changes alter choices. A gain here would justify a wider
study of links, with no promotion into chat.

## After opening the 12 pairs

Links recovered three pairs. Test two ablations without selecting
a new model. Keep all cross-window links except those with the tail.
Predict zero pairs given the name change is at the end of each
question. Separately corrupt the ordered addresses of all reference
programs. Predict every previously completed pair fails, with at
least one new completion from a previously reversed pair. Keep these
post-hoc checks separate from the first comparisons.

## Before enumerating support orientations

After seeing 3 of 12, a reviewer proposed a more demanding
control. Flip both program orders consistently within any subset
of the six reference pairs. Enumerate all 64 orientations including
the original. Preserve query order, links, ties and demonstrations.
Predict at least 8 orientations including the original tie or beat
three. This is a sensitivity analysis on chosen items. No
assumption that these reference mappings are exchangeable in
natural English is justified.

## Decision

Keep the anonymous identity diagnostic. Reject nearest-example
routing. Preserving a reference is necessary here, and a match on
repetitions still gives weak evidence about the transfer direction.
[All choices and sources](../../experiments/results/operation_exchange.json)
are retained. [Demonstrations](../../experiments/operation_exchange_support.py)
and [questions](../../experiments/operation_exchange_probes.py) had
separate authors. These are constructed contrasts. No people were
recruited to test the interface.

For example, “Velnix handed Drovak 43 tokens. Drovak handed Velnix
16 tokens.” Drovak gained 27 and Velnix lost 27. The linked lookup
answered **both backwards**. A different transfer using “pay”
worked in both directions. An example can bind the people yet
fail to establish which role received the tokens.

| Method | Right of 24 | Both of 12 |
|---|---:|---:|
| First minus second | 7 | 0 |
| Position only | 9 | 0 |
| Local words | 7 | 0 |
| Local words and repeated flags | 8 | 0 |
| Local words and equality links | 11 | 3 |
| Frozen open choice, seeds 11 / 23 / 47 | 6 / 4 / 1 | 0 / 0 / 0 |
| Same readers restricted to subtraction | 12 / 10 / 11 | 0 / 0 / 0 |

All 24 names were outside the shared learned vocabulary. Swapping
the names consistently changed zero decisions for each method.
Repetitions alone cannot resolve a reversal where both names repeat.
Global anonymous IDs separated all twelve pairs. Local links kept
ten distinct. In `receiving-1` the requested person appeared too
early for the final eight tokens. In `receiving-4` the relevant
names lay beyond the four-token neighborhood. All 24 local-only
choices tied across at least two candidate programs. One link
choice tied. All six answers in the three completed pairs had
unique winning programs. Links are added to local words. Repeated
flags are a separate control. Only the lookup sees demonstrations.

The linked method completed one pair each in active, receiving
and mixed constructions. One of six distractor pairs passed.
It got four individual distractor items right against one for
fixed subtraction and lost at least one of that control's hits.
All three frozen readers missed more than half the pairs. The
conditional forecast about active-only training is untested.
No such reader was trained.

Removing only links to the final eight tokens gave 9/24 and
zero pairs. Reversing every reference program gave 6/24 and one
pair, the previously reversed token transfer. Flipping references
in all possible combinations yielded the following pair counts.

| Complete pairs | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Orientations | 8 | 24 | 8 | 8 | 16 |

**24 of 64** including the original tied or beat its three.
This sensitivity check met the prediction. It weakens the case
that the demonstrations taught the desired relationship. Next
compare full-sequence identity with actual transfer-role supervision
and independently vary which person, verb and noun the question
refers to. Require retention under paraphrase and reversal before
testing chat routing.

Run `python experiments/operation_exchange.py` with the frozen
weights in [0085](0085-rust-operations.md). Run
`python -m unittest tests.test_operation_exchange` for independent
offline replay of the symbolic comparisons and all 64 orientations.
