# What should it cost to start over?

The [native vote](../../docs/adr/0115-native-vote.md) took less
time per four turns than resetting the same chat. Measure the
suspected source before replacing anything.

Compare full reconstruction of the twenty scale laws on each
call with a one-entry cache keyed by all four current corpus
contents and the ordered name declarations. Re-read every file.
A control that trusts only file size and timestamp must miss a
valid same-size change with restored timestamp. Require fresh
mutable mappings, independent aliases, missing and malformed
source errors, and isolation between chats. Retain the existing
private-state reset and model selection.

Predict that the full loader takes over 60% of reset time.
Require a reduction of at least 30% in both median and p95
warm reset latency in three paired runs of at least 128 sessions
per implementation on prior conversations. Report uncached reads
and warm reuse separately. Include full conversations and reset
in total elapsed time. Compare replies and source histories,
all 1,750 public responses and 16 scripts, including failures.
No change to the Rust decision functions, user commands,
language training, verification rules or benchmark scoring.
Reject reuse if it drops a change, shares a mutable value,
alters a response or fails the time requirement.
