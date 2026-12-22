# 0092 — What changes if we accept Jo's report?

**First construction freeze.** This registers the [two-view design](../DESIGN-what-follows.md)
before implementation, independent labels or scoring. It covers supplied
readings at a single instant. It has no authority to change chat memory.
[Corrected requests](../DESIGN-corrected-requests.md) remain separate.

The [source manifest](../../experiments/possibilities/sources.json) is
`possibility_sources/1`. Its SHA-256 over UTF-8 with LF line endings,
including the final newline, is
`64fe00388f30952e13f4a2f99c2481eb6e0e1a35b1f5d71d10c2e7834c7103d2`.
Preserve the original if a defect stops construction.

## Record schema for independent labelling

The only objects are the red box and the blue box. Each can be full
or not full. In assignment IDs the first digit describes red and the
second blue. A one means full. Use exactly `00`, `01`, `10`, `11` in
that order. Every mask is a string of four binary digits in that order.
A one in the mask allows the corresponding assignment.

Each source has a unique ID, one verbatim sentence and four separate
reading fields. The grammar is closed.

* `speaker` identifies who makes the claim, `user` or `Jo`.
  `force` is `assert` or `doubt` for the user, `report` for Jo.
* `formula` is an array. `["full", object]` refers to fullness.
  `["or", left, right]` includes both. `["implies", left, right]`
  rules out a full left box with a nonfull right box. The two arguments
  of each binary formula are distinct.
* `polarity` is `positive` or `negative`. Only a literal may be negative.
  The source mask describes the signed proposition alone, even for a
  doubt or report. Whether it constrains the answer depends on the view.

Take the cases in manifest order. For each case take `endorsed` then
`assumed`, and within each view query `red` then `blue`. Each case
lists distinct source IDs in reading order with at most one report.
Accept all user assertions. Defer a doubt in both views with reason
`doubt`. Defer Jo's report in `endorsed` with reason `report`. In
`assumed` add that report as an explicit assumption. With no report the
two answers must agree. Neither view carries any state to another.
Only accepted propositions constrain the assignments.

Write one `possibility_record/1` per key. These are the exact fields.

| Field | Required value |
|---|---|
| `format`, `manifest_sha256` | `possibility_record/1` and the source digest |
| `case`, `view`, `query` | Unique triple of case ID, view name and object ID |
| `sources`, `spans` | Ordered arrays of source IDs and corresponding verbatim sentences including deferred sources |
| `accepted`, `deferred` | Accepted ID array and array of `[id, reason]` pairs, each preserving source order and together covering each source once |
| `bits` | Four-character mask of the compatible assignments for this view |
| `status`, `answer` | `forced` with JSON Boolean for unanimous surviving values, `open` with null when both values survive, `inconsistent` with null when none survive |
| `witnesses` | All and only surviving assignment IDs in manifest order for a forced answer. For open use the first surviving false witness followed by the first surviving true witness. For inconsistency use an empty array. |

## Construction and predictions

Require all ten independent source masks and all 64 independently
labelled records. Review the English against those readings separately.
Freeze the complete labels and digests in a second commit before
evaluation. Keep the checker's private labels separate from evaluator
inputs. No expected mask, witness or result may enter the evaluator.
A missing reading, disagreement in review or absent contrast stops the
construction. Publish counts by view and outcome including forced
true and forced false separately. Keep every miss in its denominator.

Give the independent author only the manifest, its digest and the
record schema above. Withhold the predictions and corruption targets.

The four negatives are construction refusals. Each lacks a supported
reading. `n01` leaves the scope of Jo's speech ambiguous, `n02` denies
credibility, `n03` spans different times and `n04` leaves the referent
ambiguous. Reasons are trusted annotations by the author, withheld
from evaluation. Require refusal at intake for absent readings and
zero records. No score for guessing why the author withheld a reading.
Recognizing such prose automatically would require a separate test.

Before labels or code exist, we predict three outcomes.

* In `c09` and `c10` exchange red and blue between the user and Jo.
  Lowercase the concatenated source texts and count runs of ASCII
  letters with multiplicity. Both inventories must match. The endorsed
  red answer should change from forced true to open. Adding Jo should
  settle the open question. Each reported case has a case with the
  report removed and every other source unchanged. In addition,
  `c08` and `c15` keep every proposition in the same order and
  change only the source of the final blue assertion. Both answers
  should reopen in the endorsed view and agree in the assumed view.
* For the endorsed blue question in `c13`, hiding `jr` gives `c06`
  and should leave the answer unchanged. Hiding `nr` gives `c12`
  and should reopen the question. Accepting Jo as well in `c13`
  should expose a contradiction.
* Expect each control to miss at least one key, the later evaluator
  and checker to agree on every clean record, and all nine registered
  changes to be detected. A shared mistake in the authored readings
  could still survive. Keep any demonstration outside this population.

## Control scores before the evaluator

Score exact `(status, answer)` on each of the 64 keys against the
independent labels, grouped by view. Report failures by key. A perfect
control or a missing separating example voids that distinction.

1. Always return open.
2. Take the last source mentioning the query object in its formula,
   ignoring force, speaker and connectives. Predict forced true for
   positive polarity and forced false for negative. Return open if absent.
3. Treat every report as a user assertion in both views. Keep doubts
   deferred. For this control use the independent masks under that
   policy. Compare especially the endorsed answers.

## Nine executable checks required after construction

Keep the trusted manifest and private labels fixed. Apply one change
at a time to an otherwise clean candidate. For source edits change
the supplied reading before evaluation. For output edits change the
returned records before verification. Never refresh a trusted digest
to admit an edit. Check the indicated stage first for that defect.

| ID | Literal change | Required rejection stage |
|---|---|---|
| M1 | Remove the four `c01` records. | Coverage, missing key |
| M2 | Append a second copy of the four `c01` records. | Coverage, duplicate key before indexing |
| M3 | In reading `jr` replace speaker `Jo` with `user` and keep force `report`. | Reading, speaker |
| M4 | In reading `nr` replace force `assert` with `doubt`. Keep the negative polarity. | Reading, force |
| M5 | In `c09 endorsed blue` replace `accepted` by `["r","jb"]` and `deferred` by `[]`. | View policy, source partition |
| M6 | In `c01 endorsed red` change `bits` from `0011` to `0001`. | Compatibility, incorrect mask |
| M7 | In `c01 endorsed blue` replace the first witness `10` with `00`. | Witness, incompatible assignment |
| M8 | Exchange the `view` fields on `c09 endorsed blue` and `c09 assumed blue`, leaving their other fields untouched. | View policy, source partition after matching by key |
| M9 | In `c07 endorsed red` change `status` to `forced` and `answer` to `true`. | Conclusion, answer on inconsistent premises |

Compare speaker and then force against the trusted roster before any
generic speaker and force validation. Compare each other reading field
before comparing its computed mask with the independent source mask.
Check every source mask before combining constraints. Match complete
records by key, checking coverage, provenance, view policy, bits,
conclusion and witnesses in order. Check canonical replay in manifest
order and unchanged memory before and after every view. For M8 a
mere change of output order must never be the reason for rejection.
An undetected edit, wrong clean result or missing expected rejection
fails its check. Distinguish a malformed submission from a valid
reading yielding an incorrect conclusion.

## Language support

Eligible learned readers and supported source IDs are both empty
at this freeze. The existing quantity readers require a number.
Score no language accuracy and make no claim about ordinary usage.
Before any future inference freeze model hashes, the grammar mapping,
supported source IDs and scoring. Give the model only the source text,
without tags, IDs, future turns or labels. Report supported and total
counts, exact readings, errors, declines and any unauthorized write
separately from reasoning under supplied readings.
