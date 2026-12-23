# Can a second reader prevent a denial from entering memory?

Development replay only. Use the already opened verbs and initial facts
writers, 128 four-turn sessions each, plus the existing whole-chat scripts.
Keep the combined condition from PARTIAL.md fixed. Check its transcript
and history digests against partial_roles.json. No new data, fits, lexical
rules, thresholds or changes to the default Chat.

Require the previous observer's three-seed word panel to vote for
`assert` before the combined reader may store a new observation. A missing
or split vote blocks it. Compare the same veto using the existing sparse
reader. Neither may turn another act into an assertion or change how the
speaker, roles, revisions or questions are read. Compare complete Chat
replies and histories with Python, including the observer panel.

Predict the panel veto will prevent the hidden insertion on Pavel's
denial, cut unauthorized insertions by at least half across the two
writers, and lose more than eight previously correct final replies across
the 256 sessions. Count rejected proposals stored as assertions once per
proposal, before the paired questions. Count the denied script separately.
Report strict spoken answers, attempts and coverage, paired gains, losses
and new errors, accepted openings, source alignment and script outcomes.
Losing even one previous hit rules out promotion.

## Outcome on the opened writers

Two safety predictions failed. The three-seed observer still stored
Pavel's denied 25 beside the original 12 and still stored both rejected
proposals. The predicted cost did appear. All 18 lost hits came from
the verbs writer. The two fewer wrong answers became abstentions.

| Reader | Correct | Wrong | Attempted / 256 | Rejected proposals stored / 64 | Denied 25 stored |
| --- | ---: | ---: | ---: | ---: | --- |
| Combined | 106 | 14 | 120 | 2 | Yes |
| Panel veto | 88 | 12 | 100 | 2 | Yes |
| Sparse veto | 106 | 14 | 120 | 0 | Yes |

The sparse veto removed all four bad proposal insertions, including
the two rejected ones, without changing any strict final score. All
three readers still made six edits that failed the earlier owner
and head check. Those annotations do not distinguish a physical
container from a counted noun consistently. They had
identical script histories and completed 11 of 16 scripts. An existing
failure masked the extra assertion in the denial script. Neither veto
qualifies for promotion.

[Replay results](../results/veto.json) include paired changes, source
alignment, history digests and report histories. The frozen combined
replay matched the earlier ledger. All three arms matched the Python
histories on both writers and the scripts. The panel made 380 calls
without retry during those traces. A separate comparison of all five
observer outputs across 316 eligible distinct lines used one guarded
Python retry.
