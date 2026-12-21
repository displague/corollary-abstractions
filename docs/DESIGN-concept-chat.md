# Can a chat learn a new word without training?

[Decision record](adr/0031-reader-replacement.md) · [Training](../experiments/train_concepts.py)
· [First comparison](../experiments/results/concept_trial.json)

## Before opening C and D

The first two sets were sealed before fitting and opened after
`a1864d1`. Both English panels failed to complete any of the 24
conversations, though the replay panel accepted 10 new definitions.
The position control completed 13 but wrote 25 unsupported records
in 32 attempts. The task-only panel completed three, with two false
writes. The predicted pretraining advantage failed. Two of three
individual replay seeds completed one conversation each. The protected
example worked for every panel, even position. It has little value
as a claim of generalization.

The first run stopped at the final tagging check before saving the
report. The CPU differed by 1–5 correct positions from GPU evaluation
on 111,719 tags. Repeating on the training device reproduced all six
counts exactly. We added a device option for that check and reran
the unchanged dialogue scoring.

Examining the first set suggested an experiment. The model often
chose the right action but pointed to a descriptive noun instead
of the new word. Once chat knows the term and its contents, an
unambiguous reference may already be recoverable from the record.

Keep the three replay weights and their handling of new definitions
fixed. For follow-ups, combine majority action selection with exact
references to a stored term, contents and a unique quantity. Keep
the existing proposal if the narrower operation does not apply.
No additional training or phrase patterns. Include attempts to write
unrelated contents after a valid exchange. Predict more complete
dialogues and no additional false writes. Run the replacement test
separately on development A/B and fresh C/D. Require a pass on both
and a working protected example to change the initial binding of
the experimental option. Keep prior readers available independently.

Two more independent sets with the same counts have original hashes
`1cd67b2b3076690c52570330accbd2746ed97cf601a4b7c66346164f8f0d21e6`
and `64b215f8bf4cc1fc89b01f544bd5703dfd03db87e84bbb4761bb4f2592117f25`.
The first two sets are development evidence from this point on.

## Development result before the second test

Session binding on A/B recovered six complete dialogues and increased
correct turns from 25 to 33. Both readers wrote two false definitions.
Neither changed the record in eight additional, known interruption
probes. The script measures those separately. The timing check uses
80 warm turns of the glippet script, with all three voters on one CPU
thread. The same input type now exposes the previously stored unit
label to the composition. No magnitude or answer enters the network.
The original replay network ignores this additional field.
