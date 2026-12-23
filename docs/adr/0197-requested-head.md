# 0197. Which quantity is being asked for?

## Registration

The [previous intervention](0196-written-quantities.md) on the opened
eight explicit histories changed zero of sixteen. Editing both
utterances by hand brought fourteen into range. The test here uses
the original turns unedited. Infer the relation and the requested
quantity jointly in the ordinary Rust session.

Learn a small, three-seed neural proposer for interrogatively
modified nominal heads from UD English EWT train only. Use
dependency supervision and structural features, freeze weights
before live tests, compare to a simple position control on EWT
dev. Expect useful discrimination but scarce evidence, with no
assumed neural advantage. Do not learn the arithmetic or allow
a vote to decide ownership. Require independent grammatical
and lexical evidence for the relation, the two units, the owner
and the question, including case or genitive attachment. Check
consequences and undo arithmetic as in the existing session.
Keep alternatives, original addresses, adverse scope and
disputes. No phrase lists, generation, inserted premises or
caller hints.

Compare the previous session, rate extension alone, request
extension alone, both together and a non-neural control. Expect
more than eight answers on the sixteen opened targets with both
and fewer with either alone. A simple first-unit policy could
be perfect on those targets. Include reversed, irrelevant,
negated and modified arguments, unsupported operations, stale
changes, next owners and different lexical realizations. Protect
the prior 883 turns and the 160 spelling turns and check the
102 freer turns separately. Report any changed dispositions,
unsupported assertions and eligible regression explicitly.
Check fresh independent conversations authored after freezing
and before opening the key. Expect at least one gain and
fewer than half the freer conversations fully solved.

Use direct Rust, ordinary chat without flags and actual Chat
Completions and Responses, including next-turn state and
citations. Measure costs and remaining Python. Retain earlier
assets, profiles, separate receipt studies and release gates.

## Development observations before the second build

The first integrated development replay recovered 10/16 (all
ten also possible without neural scores). The freer set still
gave zero. The first rate-only control was vacuous, since a new
relation required the new question code. Let that offline control
feed the old request verifier directly. The first build also
overrode an old single-verb analysis, losing previously valid
answers without a repeated unit. Keep both analyses available.

Independent review found false commitments on obligation,
exclusion of an owner and a contradictory suffix. An acquisition
hypernym also admitted borrowing. Test these mutations before
freezing. Require direct operation senses, whole-utterance
coverage, coordination for an abbreviated change of owner, and
distinguish modal ability from other possibilities using annotated
train examples. EWT train lines 49475, 132981, 165227, 174508
illustrate reach, hypothetical capacity, cognition and a resource
limit. These are manual lexical sense annotations, not model
predictions. Lines 97041, 107517, 217660 and 190500 illustrate
the ambiguity of the same modal family. Never interpret a
possible conversion as an obligation or a completed transaction.

On the remaining six, replacing an unknown common container noun
with a known one restored two answers. EWT also annotates
instrumental case including the quantified purchase on line
227780. Test a shared OEWN nominal head with all four addresses
and the dominant EWT instrument marker with an independently
supported purchase. Expect two more answers each, still withhold
entitlement. These histories are open development data.

## Safety amendment before inspecting fresh inputs

Independent review of the first freeze (`0e2f3d4`) detected
that a full repeat after an ambiguous change to the common
container noun ignored that change. Four nominal spans reached
the explanation but did not participate in revision checking.
Record both freezes and compare the same inputs. Add the four
addresses to revision evidence. Predict clarification on an
unresolved reference to that noun, no change on unrelated
objects, and identical numerical decisions on earlier sets.
The key remains unopened. No change to the fitted reader.

## Outcome

**The fresh prediction failed.** On the
[new dialogues](../../experiments/live_session/seventh.json)
the two native versions deferred all 69 times. No numerical
hit in 28 opportunities, no targeted clarification in two
genuine disputes. The missing event was safely unanswered.
The ordinary prompt showed the earlier fallback 69 times.
It offered no correct answers and gave one unsolicited,
unsupported “36 enamel” on history 5 turn 1 in both cuts.
No numerical answer came from the HTTP profile on these
dialogues. Neither shared refusal nor fallback is a success.

| Original turns, no edits | Before | Rate only | Request only | Structural | Joint | Joint visible CLI matches |
|---|---:|---:|---:|---:|---:|---:|
| [Opened explicit](../../experiments/live_session/simple.json) | 0/16 | 0/16 | 2/16 | 14/16 | 14/16 | 40/40 |
| [Opened harder](../../experiments/live_session/sixth.json) | 0/44 | 0/44 | 0/44 | 0/44 | 0/44 | 20/102 |
| Fresh focused | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/30 |
| Fresh freer | 0/16 | 0/16 | 0/16 | 0/16 | 0/16 | 0/39 |

[Paired results](../../experiments/live_session/attachment.json)
use the [previous convention](0195-reporters.md#replay-and-scope).
The first two rows use the retained controls from `eadb553`,
unchanged at `3efd1f5`. The fresh previous run was `3efd1f5`.
The new run was `ca67d52`. First freeze `0e2f3d4` preceded
independent authorship. Both freezes' five-arm replies agreed
in text and kind on all 211 turns. The added source addresses
change evidence on the explicit set only. The fresh five-arm
streams were byte-identical. Collectors for both live cuts and
both native replays finished before opening the
[key](../../experiments/live_session/seventh-key.json).
A separate reviewer verified the keys, owners, conditions and
all 14 supported replies. No incorrect native number. All
HTTP text and evidence matched the direct result at every
step on each cut. Prompt profiling on the candidate confirmed
the direct Rust result internally on all 211 turns, 60 native
visible replies and 151 fallbacks. All native writes zero.
This says nothing about a fallback engine's internal state.

Seven of eight opened explicit dialogues now work completely.
The two withheld questions ask about claiming vouchers.
A conversion rate does not necessarily confer entitlement.
The 14 results assume proportional conversion of the entire
holding, including amounts that do not divide into whole lots.
No integer bundle restriction was specified. The first-unit
control picks the requested noun in all 16. There is **no
demonstrated incremental neural gain in conversation**.

The [reader](../../experiments/rust_executor/src/request_head.rs)
uses adjacent lexical role frequencies from EWT train, leaving
out the candidate spelling. Three 81-parameter networks, seeds
17, 43, 89, occupy 486 bytes as signed Q12 weights, excluding
the external index. Positives are directly interrogatively
modified nominal heads or heads with interrogatively modified
adjectives. Train 146/46,737, dev 24/5,920. Numbers below are
token decisions given corpus nominal candidates.

| EWT dev | Correct heads | False positives | Missed |
|---|---:|---:|---:|
| First nominal | 14 | 1,704 | 10 |
| First nominal after a possible cue | 20 | 198 | 4 |
| Seed 17 | 16 | 59 | 8 |
| Seed 43 | 19 | 72 | 5 |
| Seed 89 | 19 | 99 | 5 |
| Unanimous | 16 | 58 | 8 |

The unanimity precision of 21.6% is insufficient for selection.
All three fits use one corpus. Check the proposed result and
its competitor separately against UD arcs, OEWN senses, owner,
role, direction, complete clauses and arithmetic. Only then
emit the two score triples, exact conditional conclusion and
sources. Grammar includes a manually constrained set of possible
relations and four annotated modal uses. The scores are signed
activations, not probabilities. A repeated head carries one
possible noun sense, not a disambiguated entity type. The
positive modal reading remains conditional. Instrumental case
has only six of ten independent marker witnesses. No new
English phrase list, inference server or text rewriting.

A key remaining bottleneck precedes that comparison.
[Quantity extraction](../../experiments/rust_executor/src/relation_inputs.rs)
takes only the first word after each number. In the third
fresh dialogue this yields “brass” and “meal” instead of the
complete units. The reward relation in the fifth first turn
is also separated by other arguments. Neither reaches an
accepted rate. The new head reader only participates after
a paired scene is proposed. Zero engagement is evidence
against adequacy of that ordering. Next preserve nominal
alternatives before the rate gate and distinguish a statement
of terms from a demand to multiply. Test the unopened history
criterion again on new authors after any change.

### Replay and cost

Follow [local qualification](0190-live-session.md#replay-and-rollback).
Use both manifest-verified EWT files in the directory below.
From the repository root in PowerShell run

```powershell
$manifest = 'experiments/rust_executor/Cargo.toml'
$env:COROLLARY_REQUEST_HEAD_ARCHIVES = (Resolve-Path data_sources/archives/ewt).Path
cargo test --release --locked --offline --manifest-path $manifest --lib request_head::tests::rebuild -- --ignored --nocapture
cargo test --release --locked --offline --manifest-path $manifest --test session -- --ignored
cargo build --release --locked --offline --manifest-path $manifest --example question_controls
python experiments/live_session_check.py experiments/live_session/seventh.json seventh-run.json
```

Send each input array to `question_controls` on stdin as
one raw line per message and one reset between histories.
Hash UTF-8 LF-delimited JSON replies including resets. The
library-only controls deliberately expose the old request
verifier to the new rate on its own. Neither the prompt nor
the service accepts this policy as a parameter. No checkpoint
loading or runtime training is needed for the frozen weights.

The two live endpoints' answered-turn medians were 1.488 and
1.507 ms. On fresh deferrals the medians were 1.060 and
1.133 ms, p95 24.508 and 18.739 ms. Server boot 7.513 s.
The earlier 1,043 direct replies retained their digests.
Replaying them through the prompt and both live HTTP paths
took 22.940 s in a warm host including startup. The 944
non-quotation turns retained full prompt stdout and HTTP
extensions. The 99 quotation controls retained their direct
digest and safeguards. See [costs](../CONSOLIDATION.md).
Use `3efd1f5` with its own build and local qualification
for rollback. All historical profiles and assets retained.
No release, checkpoint retirement or general benchmark claim.
