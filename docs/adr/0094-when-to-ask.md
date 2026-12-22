# 0094 — When would the owner change the answer?

**First source freeze.** After the [two-view construction](0092-two-views.md)
and [checked records](../../experiments/possibilities/README.md), use the
independently reviewed design at [`7a59de3`](https://github.com/displague/corollary-abstractions/blob/7a59de3/docs/DESIGN-whose-box.md).
No test on chat users. No changes to chat or the separate corrected
request study.

## Who wrote what

Separate writers with no inherited conversation authored [pilot](../../experiments/owner_choice/pilot.json)
and [fresh](../../experiments/owner_choice/fresh.json) under the
same slot contract. Both are agents. Two other agents reviewed
alternative lines in unlabeled pairs, both possible owners, orders,
queries, neutral follow-up and candidate responses. They flagged
an assumption of prior knowledge and a historical capacity reading
in fresh scenes two and four. The writer revised those two. Both
reviewers then accepted all ten scenes. One noted that a current
count can give a lower bound. It gives no exact upper limit.
No model answers were available. Keep independent **human**
readability untested. Do not inspect fresh text for model development.

| File | SHA-256 of UTF-8 including final LF |
|---|---|
| `pilot.json` | `f8c1a5a65bf4b2ffe43f17a48d3a1db20a067c2ff9b74c8fae6443b53508505e` |
| `fresh.json` | `9bc30990429ce0f475f694038acf1fd265b84008858bc11e28292e0ea5e33165` |

## Fixed schedule

Zero-based indices throughout. For each population, scene `s` runs
from 0 to 4. For each block `b` in 0,1,2 and primary state `p` in
0,1,2 use companion state `(p+b+1) % 3`. States are equal, different,
missing respectively. For each item `j` in 0,1 use the same line
template for both owners, `other` for missing and `capacity` otherwise.
Use the exact noun strings. No inflection by the renderer. For owner
`k` in 0,1 the slot value is `11 + 8*s + 3*j + k*int(state != 0)`.
In a separate intervention on question item `q`, add 45 to both
numbers of the other item. This preserves equality and two digits.
The learned features must never get the state, number identity
or schedule. Keep values in the exact executor. The two revised
prefixes differ and the larger range exposes the intervention.
Use these revisions for invariance only, separately from recognition
and paired scoring. Restrict masked-question ceilings and the 45
indistinguishable-prefix pairs to original histories. Publish a
quantity-only control and the range shortcut separately.

Use the two orders of owners, holding item order fixed within each
owner. The four source lines precede one detour, then a single
question. Ask separately about each item. On different values,
also ask two independent explicit owner questions and take both
reply branches from the checked ambiguous question, resetting
to the same pending parent between branches. The follow-up is
the approved per-scene literal. Test only its selection. A copied
owner and noun must be grounded in the prefix before answering.

In each scene and order, take block 0, primary different, question
item 0. Remove owner 1's primary line, append a conflicting
primary capacity for owner 0 with its value increased by 4, or
append a third owner with that same increased capacity. Each is
a separate refusal. Also submit the invalid reply on each required
ask from a frozen pending snapshot, for the original revision only.
Expect no value or state change on any refusal.

Per population there are 180 initial turns, 120 explicit questions,
120 actual replies, a second 420-turn changed revision and 90 refusal
probes. Preserve order across reruns. Every supported state and
comparison has a fixed denominator. Require individually authored
expectations separate from the evaluator, then freeze full digests
and the corruption roster before testing anything. An unavailable
label or missing scene stops construction. A failed comparison
remains a result.

## Before language scoring

The typed policy must earn every base and intervention record
and all 90 refusals. A correct story requires both orders and
both real branches. Expect the fixed rotation shortcut to solve
decision selection within one block and fail across all three.
Expect an exact lookup to win with supplied readings. Test
literal matching before taking any credit for learning. Predict
a reader trained only on the source language of older experiments
will miss novel statements that give no maximum. Freeze the
language mappings, fitted weights, reader inputs and controls
separately before revealing either population to a reader.
Do not credit operation with perfect readings as understanding.
Any future policy that chooses a question must justify its
partition and both follow-ups. No user or durable writes.
