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

## Before fitting

The first-position control got 14/16 opened pairs and 64/256
crossed positions. One of the four templates introduced an extra
capital I before the names. Keep that version, and repeat with
lowercase we in exactly the same place. Predict 128/256 for
each positional choice on the version with two capitals, with
unchanged failure to distinguish actions.

## Before the independent writer

Keep the frozen reader. Use the new person and verb positions
only at the prior source boundary, after the existing eligibility
and category votes. The first title control and the three new
fits replace person addresses at that point. Unchanged spelling
or a shared EWT train lemma can link predicted actions. Withhold
if two predicted actions disagree. If one is missing, mark the
link unchecked and retain other decisions. Also remove just the
identity comparison, just the action comparison, or just the
lexicon. Keep all earlier one-turn and two-turn reports.
Test the full learned path against Torch, the prior arithmetic
preparation, one shared preparation and explicit tensor types.
Expect unchanged public answers and evidence, as public requests
start with empty histories. Predict at least 10% lower total
time on the 1,750 prompts with shared native preparation than
with three encodings. Treat any gain over shared Python with
explicit types as uncertain.

Request six paired actor changes, four action changes and two
unnamed controls. Use ordinary wording, including invented verbs.
Require a correct number plus actual refusal on the other side.
Separately require matching source, both operand positions, both
verb and person addresses where supplied, and the right person
or action veto. An unanswered question is insufficient evidence
that identity was checked. No labels enter Chat. Use both
reference prompts and retain first replies for blind grading.

## Two interventions after opening the new histories

The preselected joint reader gave no final number. Twelve links
were ambiguous, three verb pairs disagreed and nine requests
never reached the new reader. Do not alter that result. Freeze
two label-free interventions before inspecting their effects.

* Give the source tagger the unique sentence with at least
  two explicit digit mentions, when there is one. Keep every
  digit amount in that sentence or use the full statement.
  Return positions in the original source. Never change the
  text used for eligibility, lexical lookup or arithmetic.
* In addition to exact and observed EWT lemma links, allow the
  existing regular verb inflections from the WordNet adapter
  between two predicted verbs. Record this weaker basis. Such
  spelling is a hypothesis, even for a previously unseen word.

Cross both interventions on the frozen joint reader and run
both on generated-only as a comparison. Expect narrower scope
to remove at least four ambiguous histories and regular forms to
recover at least one legitimate link. Expect at least one right
answer and fewer than six on the now opened 14 questions. Expect
at least one previously correct answer lost on an older writer.
Do not count those as fresh. Check fresh actor and verb changes
in another independent round. Predict at least one supported
pair and a remaining deficit against numeric Qwen. Retain all
prior decisions, keys and scoring criteria.

## Opened history control

On the second set ordinary Chat preempted six histories before
the next turn. Replay both opened sets unchanged except for
allowing a previously answered message to reach the ordinary
fallback as a proposed source. Keep the actual first reply,
ordinary memory and all other priority decisions. No model
updates. Compare with and without the new role checks. Predict
at least one more correct numerical answer and at least one
additional unsupported number for the old reader on the two
sets together. Predict at least one history will still fail to
reach the new reader even with this intervention. Count all
reversals, including any silent change to first replies.

Audit training exposure on both independent writers after
capture. Predict no verbatim integer-bearing scenes but some
question encodings shared with the generators, especially under
case erasure. Test literal and encoded overlap separately.
