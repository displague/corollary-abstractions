# Whose rule is it?

Start at `03328b8`. In the [object study](0033-object-quantities.md)
the 12 failures after a successful definition were E6, E8, E10,
E13, F1, F3, F5, F6, F7, F12, F14 and F15. The old proposal was
pass seven times, had a missing address once, used the same source
and target twice and proposed a definition twice. E31 stored a rule under explicit uncertainty.
These are now development cases.

## Decisions before training

Use the existing chat and record, validate proposed addresses, then
execute the existing predicates. A turn can contain a condition without
establishing a rule. Learn the predicate, the role of the clause and
the speaker. Test negation of the condition separately from negation
of the claim. Keep non-assertions out of the rule store. A rejected
rule does not erase a previous rule. Do not train during chat, call
a generator for answers or add phrase recognition in the interpreter.

Train independent readers at seeds 11, 23 and 47 on generated
utterances. Compare ordered input with exact record matches marked,
ordered input without these matches and an order-invariant control.
Retain the original reader. Expect the marked sequence model to
recover at least eight of the 12 rules, prevent the write on E31 and
keep all 37 old complete conversations. Report unsupported writes
even when accuracy improves. Select a candidate before opening
independent fixtures. Preserve all weights for replay.

## Independent tests

J and K each contain 18 new scripts covering nine predicates. Give
each affirmative rule two alternative turns with the same vocabulary
in a non-teaching context. Test the actual chat end to end and the
rule after supplying the definition. Count exact rules and positions,
safe non-writes, recognized stances, and pairs where both the rule
and its contrasts succeed. Include a changed inventory. L reverses
speaker roles with both names in the same order in 12 pairs.
Score both reports together. First and last name strategies must
fail the paired metric. Mask direct record matches for the unmarked
arm. Check overlap after encoding and distinguish retained safety
from identifying a non-assertion correctly.

Predict improved coverage on both writers, at least half of new
rules exact with setup, at least one unsupported write or incorrect
rule, better speaker pairs than name order at each seed and better
joint interpretation than pooled input. Do not assume any one writer
represents ordinary conversation. Keep a new reader experimental if
it loses prior protected results. Preserve blind evidence unchanged.

J, K and L original SHA-256 values respectively
`f93729ef415461ba9fd71d0d85190220f17e9b12a2cebe6944d9e67ac7a870c9`
`493373afd3914ae2b946704b0e152609767b622f22e885ab95e0ce714ad1e1bc`
`512a506c71436c4e757db0bd74a940fdfb6f9870ca17dba84b31f2cdd56fe590`.
