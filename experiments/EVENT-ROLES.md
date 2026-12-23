# Did the right person do the right thing?

## Frozen questions before the first measurement

[The last reader](../docs/adr/0135-typed-requests.md) got zero
complete person addresses on 16 named histories despite perfect
training controls. The anonymous spelling survived outside the
model. Its input had discarded capitalization, and it had to find
both roles in a joint reading with no explicit turn marker.

First try a symbolic control before training anything. Use a
single noninitial title word in the question and the first title
word after the initial word of the statement, falling back to
the initial word. Compare exact identities, a last-place variant
and a refusal everywhere. Predict at least ten complete person
addresses on the 16 opened histories and at least one error from
unrelated capitals. Even perfect positions on those examples
could be a shortcut. Include synthesized, crossed people where
the identical two names occur on either side of a verb, with
the bystander before or after the actor and the same request
about either person. Preserve both roles and use an unfamiliar
action. Expect first and last positions each at most 60%
on that balanced set. Changing the verb alone must defeat a
person-only strategy.

## Learned alternatives

Retain the frozen request reader and all three arithmetic fits.
Test separate tagging of each turn using the small inventory
architecture. Source and query roles can never see each other's
targets, and only the software compares their original words.
Train three seeds each with generated syntax, generated syntax
plus grammatical examples from the pinned English Web Treebank
training split, and the combination with case removed. Keep
artificial proper names and verbs disjoint from the test generator.
Project grammatical roles onto token positions. Proper noun and
verb tags in EWT are auxiliary tasks, not gold actor labels.
Reserve development sentences for evaluation only.

Preselect the joint three-seed vote with capitalization and
external lookup of inflected verbs from the EWT training split.
Predict at least twelve exact pairs of person addresses on the
opened 16 and a loss of at least four under case removal.
Expect joint training to improve grammatical verb detection on
EWT development over generated-only training and at least one
error on a reordered observer even with case. Measure observed
and missing names separately, with no spelling match, no action
check, positional and frozen controls. Check at least one arm
through both Torch and Rust, comparing answers and traces.

For ordinary Chat keep the same fallback boundary. Predict a
reduction in unsupported numbers on the opened 24 at some cost
in answerable questions. Compare complete public outputs, earlier
writers, both typed contrasts, all 16 scripts and opening turns.
No public routing, injected label, new phrase recognizer or
changes to default conversation. Do not train on the held-out
conversations or the public answers.

Freeze the systems before commissioning a new writer. Test at
least 12 pairs with actor changes, same people and different
actions, bystanders and unlabeled controls, including unfamiliar
verbs and different word orders. Expect the joint system to
complete at least one more actor contrast than the frozen reader,
but fewer correct numerical answers than Qwen on blind review.
Keep both reference prompts, a distinct blind reviewer, ordered
transcripts, response and resource costs, and declines separate.
No promotion on this experiment alone.
