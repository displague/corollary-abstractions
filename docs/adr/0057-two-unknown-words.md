# Can the frozen representation distinguish “quietly Tara” from “Tara quietly”?

Status measured. Proposed after [AY/AZ](0056-name-adjacency.md), before
comparing the tensors. This is a diagnosis on opened material.
The previous probe found a mistaken speaker in 86 reports
even when given the verb's position and meaning.

Select each family's report with the speaker before the
verb and the owner after it. Use the familiar equivalents
“says” and “thinks” separately. Swap the modifier and person
at the beginning, keeping all other words fixed. Compare
lowercase inputs. Count every case that lacks this form.
These are controlled fragments in casual lower case with no
extra punctuation. Adverb placement can change pragmatic
emphasis. The required speaker and the two explicit flags
are unchanged.

Measure equality of the full three inputs to the actual
owner network, whether the required speaker address changes,
and exact reading by each frozen seed and the panel. Validate
all five addresses, act, source, scope and flags. Compare
with first and second position alone on speaker location.
When the tensors are equal and required addresses differ,
a deterministic classifier over them cannot identify both.
Predict at least 44 such collisions among 48 pairs and no more
than four pairs with two exact panel readings.

Compare two additional features **without fitting**. First
mark tokens identical to previously saved owner names, using
only the two setup decisions from the recorded experiment.
Second mark any token ending in the two letters ly, an
illustrative morphology feature only. Check separability,
not whether a model uses the information. Predict prior
identity separates at least 40 pairs, morphology at least 44.
Remove all names, then include both a person's name and the
modifier as names. If the same inputs still collide, memory
alone cannot cover every case. No live reader changes.

## Result

[All bounds held](../../experiments/results/speaker_inputs.json).
All 48 pairs were eligible and collided. No seed or majority
got both readings in a pair. The latter forecast follows from
the collision bound. Across the 96 messages, exact counts for
11, 23, 47 and majority were 40, 43, 39 and 43. First and
second positions each got 48 speakers and zero pairs.

Membership in names from actual saved facts separated 46
pairs. Neither AZ6 setup statement had produced a saved
record. Empty and equally marked inputs separated zero.
The ly bit separated all 48. All modifiers here had this
ending and no names did. Challenge this confound and include
other positions before testing a successor. The person mark
is a single bit, not the complete session memory.
