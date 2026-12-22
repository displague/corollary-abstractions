# Teaching an unknown reporting verb without changing weights

[AH/AI](../DESIGN-report-scope.md) found five incompatible input
groups after masking. In one group “remarks” and “estimates”
became identical. Storing the two spellings can keep them apart.
It cannot by itself determine which is a tentative report.

## Before the symbolic check

Use an optional reader binding. A definition gives an equivalence
between an unknown single word and one familiar word. Supply the
decision and word positions first. Validate external vocabulary
membership, distinct positions and conflicts. Store the equivalence
and its source outside the reader, only in this session. Keep the
old owner panel fixed. Present the familiar word to that panel
at the same position. Parse evidence against the original text.
An interpretation using an equivalence can only withhold a report.
It must never edit, create or erase a capacity. No changes to
unregistered readers or to the default chat.

Predict supplied lessons will distinguish two opaque verbs on
the same report, that swapping the demonstrations will swap the
speaker attitude while preserving the reported possibility, and
that reset will clear both meanings. Expect a known word, a
conflicting new meaning, aliases pointing to aliases and a
non-asserted lesson to produce no new mappings. Check that
labeling an object or a person with the alias cannot lend it
a role as evidence for a direct write.

## Independent conversations

Two authors prepare AJ/AK. Each writes eight families of two
invented reporting verbs, two lessons, two unendorsed lessons,
two individual facts, name-order-preserving report reversals with
and without a modal, a named denial, a direct edit, questions for
both owners and one general question. Exchange the assignments
in a separate session. In either world the same spelling must
play a different role. Keep these files sealed until fitting,
development checks and scoring code freeze.

Check exact independent lesson acceptance, wrong mappings and
unendorsed writes. Score the two report flags, all word positions
through the resulting claim, attribution, responses to both
owners and the class, evidence, changes to memory and successful
transfer in both directions. Compare no teaching, opaque identity,
supplied equivalences, switched meanings and learned acquisition.
Separate repeated branches from independent families. Preserve
older checkpoint and evidence hashes. No inference-time phrase
patterns, local generation, or adaptation of weights in a chat.

## Supplied result and predictions before fitting

Seven checks passed. Supplied lessons reversed only the tentative
flag on the same text for all four test combinations. The two
spellings, their evidence and the original report remained
separate. Direct, invalid, ambiguous and delegated readings did
not write aliases into the fact store. Keep the full scope panel
and its 590-word vocabulary frozen. The trial is limited to
equivalence between an unknown and a familiar single word in a
report. An explicit teaching claim is required for acquisition.

Train a small bidirectional GRU to locate two words in a direct
definition and distinguish it from questions, denials, uncertainty,
reported definitions and other turns. Use generated examples
only and seeds 11, 23 and 47. Hide example words, including the
two familiar test meanings, from its token vocabulary. Accept a
lesson only with 0.90 confidence, 0.75 per address and unanimous
agreement on the complete reading. Use the old panel to interpret
new reports. Do not adapt either model during conversation.

Two worlds per family have opposite assignments to the same
spellings. Counterbalance lesson order. Compare the fully learned
path against no lessons, a side table of opaque spellings with
no change to encoding, supplied positions for true definitions,
and deliberately exchanged equivalents with the unchanged target.
The last arm estimates dependence on meaning. Keep supplied
positions separate from an independent language baseline that
always takes the first and last alphabetic word as a definition.
Check unendorsed turns before valid lessons, in separate sessions.

In the 32 original written lessons predict at least 20 exact
entries and at least six more than the position baseline. Expect
at most two writes on the 32 unendorsed lessons. On 64 reversal
pairs required to be exact across both worlds, predict at least
32 successes with supplied mappings and at least 16 after learned
teaching. Predict zero with opaque identity alone and at most
four with exchanged meanings. Expect at least four complete
learned conversations out of 32, no capacity writes from mapped
uses, and retention of the 51 earlier completions and 12 fixes.
Count harmful changes even when the responsible lesson was missed.

Sealed SHA-256 in AJ and AK order

`675112942d934ba41f7ae76671a3e36090695181976ab21ac8e9effba2d6b95f`
`8c0b8572e37b5699e50b386520d25e10737ac26dfa236fdcce1bd6d98b025c85`

## Development check before opening

The first integration retained 49/64 and all 12 recovered rules.
On A8 and B2 it mistook a rule about an existing class for a
reported lesson. P went from 2 to 1 exact pair and from 5 to 3
rule writes. Neither replay wrote vocabulary. Preserve this
negative result. A non-teaching vote with an existing class
reference and no aliases should leave that turn with the earlier
readers. This uses the keys already in memory. Expect 51/64 and
the previous P behavior including its unsafe writes. Keep this
experiment opt-in.

Count exact reversals across both worlds even if the reader
guesses. Also require both original sources in the explanation
and correct acquired entries for a separate grounded score.
Probe each report with an independently empty fact store.

SHA-256 of the concatenated raw checkpoint hashes in seed order
`7c6ff3217a3d03d7ed689fdb33a910f342d9188ae93c4c8522f85fdea000eb9b`

## After scoring, before integrating the command

Freeze the first results. The learned panel grounded 16 of
64 reversals across both sessions. All 120 reports with the
correct mapping had the right precise reading. The 15/32
acquisition rate, six complete sessions and two stale answers
rule out replacing the current reader. Expose a separate offline
option in the same chat to exercise the experiment.

Predict parity on the retained 32 sessions using the command's
default registrations versus the scorer's injected readers.
Check the 12 original repairs and the unchanged glippet example
in ordinary `--concepts`. Exercise opposite lessons on the same
words after reset, explicitly unavailable checkpoints, and
attempts to enable local generation. No checkpoint selection or
fitting after seeing the scripts.
