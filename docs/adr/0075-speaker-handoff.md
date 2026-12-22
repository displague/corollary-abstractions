# What happens to the proposed speaker?

Diagnostic on opened [BY and BZ](0074-amount-attention.md).
Attention proposed 25 of 48 exact report readings in the
original order and completed zero report controls there.
The [session](../../experiments/owned.py) can ask a second
reader to choose the speaker even when all five addresses
are already present. This may be a refusal, an improvement
or an error. Test the handoff without retraining.

Keep the caller, local lessons, full-message attention panel,
prior readers and validation intact. Intervene only on a full
report proposal from the attention panel. Supply its proposed
speaker position when the separate speaker reader would choose
a position or abstain. Use no reference positions or labels
for the intervention. Keep the external speaker reader on
other proposals. Verify the original route reproduces the
saved conversations first. Check every original and reversed
case including both name orders, ordinary direct alternatives,
known records and all follow-ups. Count new wrong speakers,
unsupported saves, losses and gains. Requiring both orders
prevents one placement from carrying the result.

Predict at least ten extra exact report controls in the
original order on empty records, at least one complete
report pair in both orders, and no change to the unsupported
save count. Predict at least one new attribution error.
An unchanged non-report result is a negative control.
All 24 report pairs also admit a name-count shortcut on
the measurement sentence. Any improvement would isolate
a failure in this composition on spent examples. It
cannot authorize a general replacement.

## Results

The [comparison](../../experiments/results/speaker_handoff.json)
reproduced every original direct, empty and preloaded row
before comparing the two routes. The intervention recomputes
the panel vote on exactly the request the speaker reader sees.
It keeps a complete, validated report address if available.
Otherwise the original speaker reader still decides. No
expected name, case ID or correct answer enters the choice.

| Order | Empty reports gained /48 | Known reports gained /48 | Complete original pairs before → after /96 |
|---|---:|---:|---:|
| As written | 25 | 25 | 11 → 23 |
| Exchanged | 20 | 18 | 14 → 21 |

None of the direct answers changed. Six more original pairs
passed both orders, giving 17/96. All six also passed with
the two names exchanged. In BY5 the system now identifies
Grant as the source of the claim about Esme's 17 marbles
in either sentence order. Keeping the proposed speaker
left unsupported saves unchanged. Empty saves stayed at 37
and 46. Saves with known records stayed at eight and seven.
No follow-up gained a write or invented a speaker.

All four predictions held. **The non-report control failed.**
In reversed BY6 the reader took “The evidence suggests”
as an assertion by someone named Evidence. It answered
“Evidence said the limit for Paulo's zavunda is 26 mugs.”
This occurred with and without previous records. No new fact
was stored, but the wrong attribution disqualifies the change.
No family passed every contrast. Treat this as a diagnosis
of how the readers interact on these examples.

Review caught a counting problem in the initial diagnostic.
A direct row also carries a flag for whether both halves of
a pair passed. A change in that flag alone could make the
direct conversation look different. We now count it separately,
require matching branch keys and check follow-up events.
The original and corrected runs had identical proposed replies
and scores. The corrected offline replay took 48 seconds.

```powershell
python experiments/speaker_handoff.py --check
```
