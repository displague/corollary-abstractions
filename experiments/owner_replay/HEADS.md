# Can an address distinguish two objects with the same owner?

After the nine fits and all of their transcripts were frozen,
the independent annotator reported four collisions on owner and
noun. Before opening any scored results for this writer, compare
the following symbolic alternatives. This is a supplied-role
diagnostic only. Never use it for training, routing or live scores.

Given the correct owner, object head and property, look up an
earlier observation by (1) owner and head, (2) the same plus
the word immediately before the head, (3) that preceding word
only when two rows match, or (4) the most recent match.
The simple address and exact pair require one match. Missing
evidence is an abstention. Use actual supplied words, never a
lexical class, story ID or requested quantity to choose a row.

Measure two query lines and four change lines once per story,
with both prior orders. Then withhold the correct source and
see whether the other source is incorrectly selected. Contrast
the original writer and the new writer. Predict the simple
address abstains on all same-owner same-head collisions with
both observations available, but makes a false selection on
all of them with one missing. Predict exact preceding words
recover at least half of the collisions and avoid more false
selections than using the extra word only for ties. Report losses
on unambiguous examples. Include synthetic controls with an
additional intervening adjective, shared local words, head
repetition and a missing source. Retain the limitations even if
this small group happens to be completely separable.

## Which word does the quantity count?

### Plan recorded before running the readers

Both writers from [ADR 0133](../../docs/adr/0133-source-counts.md)
are open. Use its pinned scenes and validated keys. Take each counted
mention once per scene across the two alternative questions. Exclude
controls. Supply only the decimal rendering of the validated amount
and the entire keyed item phrase. The frozen encoder masks the value.
Use one-based addresses including the numeral at position 1. Label
the final word as head except in the three soap phrases, where the
head is “bar” or “bars”. These are supplied conventions.

Compare first, last and the end of ADR 0133's longest known prefix
(at most three words). Then measure [the four original counted
readers](COUNTED.md), each seed and each majority. Keep wrong
addresses, zero and split votes distinct. Verify guarded native
decisions against Torch. Time warm votes separately from setup and
lookup. Report each writer separately, including multiword items.

Look up the proposed head alone against both **whole** target
phrases in the pinned WordNet. Count hits to the intended target,
hits to the other target and exact classification. A question
requires a known target, every lookup term known and the complete
membership vector correct. Also require all head addresses correct
for a stricter question count. Include the labeled head, entire
item and entire known prefix as lookup controls. Keep addresses
even when a wrong one gives the right membership. No learned
boundaries, category shortening, training or live policy changes.

Predict the last token will match or beat every majority on both
writers. Predict modified beats project on multiword items on the
second writer. Expect even labeled heads to lose at least one
question supported by full items on the first writer, and support
more questions overall than full items on the second. Treat these
as component diagnostics on known examples only.

### Results on the supplied phrases

The last token beat every majority on both writers, as predicted.
On the earlier writer it solved every address. That set cannot
distinguish a grammatical reader from a positional shortcut.
Modified beat project on the later multiword phrases, 33 to 4.
The predicted loss from labeled heads on the earlier writer
**failed**. They kept all 22 questions supported by whole items
and added five. The later gain held, from 3 to 17.

Each cell gives the earlier and later counts in that order.
The [saved results](../results/span_heads.json) retain each
address in scene and item order. “Path” requires a path from the
proposed word to the intended category. “Both” also requires the
correct head. “Questions” requires the right membership of every
item for that question. “Strict” additionally requires every
address to match, even for items outside the category.

| Method | Heads of 81 / 63 | Multiword of 18 / 43 | Path | Both | Questions of 32 / 24 | Strict |
|---|---:|---:|---:|---:|---:|---:|
| First | 63 / 23 | 0 / 3 | 59 / 12 | 56 / 10 | 18 / 2 | 14 / 0 |
| Last | 81 / 60 | 18 / 40 | 72 / 47 | 72 / 47 | 27 / 17 | 27 / 16 |
| Prefix end | 74 / 39 | 11 / 19 | 67 / 27 | 66 / 26 | 25 / 6 | 22 / 4 |
| Project | 63 / 24 | 0 / 4 | 59 / 13 | 56 / 11 | 18 / 2 | 14 / 0 |
| EWT | 72 / 52 | 9 / 32 | 67 / 38 | 65 / 37 | 21 / 9 | 18 / 4 |
| Joint | 72 / 52 | 9 / 32 | 67 / 38 | 65 / 37 | 21 / 9 | 18 / 4 |
| Modified | 72 / 53 | 9 / 33 | 67 / 39 | 65 / 38 | 21 / 10 | 18 / 4 |
| Labeled | 81 / 63 | 18 / 43 | 72 / 47 | 72 / 47 | 27 / 17 | 27 / 17 |

Looking up the **whole** known prefix supported 26 and 6
questions. Three later items lacked a known prefix. All learned
readers supplied positions. Within each arm the three seeds
agreed on every item except in joint, where seed 11 got 63 and
24 and seeds 23 and 47 got 72 and 52 each. Modified supported
both questions on eight earlier scenes and zero later scenes.

After scoring, we checked how often the encoder repeats an input.
The 81 earlier items produced five distinct arrays of IDs and
features, four repeated. The 63 later items produced nine arrays,
six repeated. No array within either writer needed two different
head positions. All ten later modified errors picked the first
word of a two-word item with a singular noun. “Tandem” still
reached “bikes”. Both mentions of “chairs” correctly reached
“chairs” but also reached “instruments”. A WordNet path can use
an unintended sense. All three soap addresses were correct for
modified, yet the whole target “bars of soap” was unknown.

### Reproduction

Use the [frozen counted fits](../../docs/adr/0121-counted.md),
qualified native reader and pinned WordNet and EWT archives.
From the repository root, run the following offline.

```powershell
python -B -m experiments.owner_replay.span_heads
python -B -m unittest tests.test_span_heads
```

The [probe](span_heads.py) checked all twelve guarded seeds and
four majorities against Torch on every occurrence. No mismatches
or retries occurred. With one CPU thread, five passes and
alternating call order, median modified votes took 28.9 and
30.2 microseconds in Rust versus 2,142.4 and 2,144.0 in Torch.
These include encoding. Tokenization, lookup, loading and
qualification are separate. Preparing modified took 332 ms
and building the noun index took 525 ms. This measures a supplied
span in isolation. It gives no evidence of source extraction,
speaker tracking, sense selection or response safety.
