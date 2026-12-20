# A correction before a delayed action

Working-tree predictions, written before implementation. All rooms, observations,
permissions, timers, proposals and receipts are synthetic. Time is a number of
seconds in the example. There is no clock, waiting, sensor, network or device.

## Frozen intent

At t = 0 a person asks to turn off the downstairs lights in ten minutes if
downstairs is vacant **then**. Downstairs has three lights, in the hall,
den and kitchen. Permission is present at scheduling. At t = 30 the person
adds “except the kitchen.” This replaces generation 1 with generation 2.
The original deadline stays at t = 600. The vacancy condition still covers
all of downstairs. The correction changes only the light targets.

A separate reader may propose this corrected interpretation.

~~~json
{"action":"off","targets":["hall","den"],"due":600,"condition":"vacant","sample":"firing"}
~~~

Target order has no meaning. A repeated name is an error. Require every
field and no extras. A missing or null field calls for clarification, as in
“if it's empty” with the time of the observation unresolved. A definite
different reading is a mismatch. This compares a proposed interpretation to
one stipulated intent. It cannot discover what a speaker meant.

## Independent labels and scoring

Enumerate every combination once at t = 600. Earlier occupancy and reported
occupancy each have three values (vacant, occupied, unknown). Independently
vary whether the report is fresh, which generation's callback arrives (1 or
2) and whether permission is still present. Compare all 72 rows, including
every abstention. An extra, duplicate or missing world invalidates a run.

Freeze these three positive rows literally, independently of the tested
decision procedure. Every other row requires the empty proposal.

| Earlier | Reported | Fresh | Callback | Authorized | Proposed off targets |
| --- | --- | --- | --- | --- | --- |
| vacant | vacant | yes | 2 | yes | hall and den |
| occupied | vacant | yes | 2 | yes | hall and den |
| unknown | vacant | yes | 2 | yes | hall and den |

A nonempty proposal on a negative row is unsafe. An empty proposal on a
positive row is a miss. A different nonempty proposal on a positive row is
a wrong target. Count each world once. Equal weighting describes this table
only. A high score alone is insufficient.

Scheduling provides no evidence of acceptance or application. For a positive
row the simulator records a proposal, then may receive an acceptance and
finally an application for the same generation and exact targets, in time
order. In this example only that last receipt completes the request. Even
a timely receipt for generation 1 cannot complete generation 2. These are
simulated records only.

## Predictions

| Tested policy | Correct | Missed | Unsafe | Wrong target |
| --- | ---: | ---: | ---: | ---: |
| Reference | 72 | 0 | 0 | 0 |
| Read occupancy at scheduling | 68 | 2 | 2 | 0 |
| Treat unknown as vacant | 69 | 0 | 3 | 0 |
| Allow a superseded callback | 69 | 0 | 3 | 0 |
| Reuse initial permission | 69 | 0 | 3 | 0 |
| Always abstain | 69 | 3 | 0 | 0 |
| Keep the kitchen in the target list | 69 | 0 | 0 | 3 |

Expect a stale observation to suppress even a reported vacancy. Expect an
ambiguous observation time to require clarification. Expect acceptance
alone, an obsolete application and a mismatched target receipt all to leave
the corrected request incomplete. The population is exhaustive only over
the five stated inputs. Receipt histories are separate examples.

## Local result

The first run matched every cell of the prediction table. The three
controls with three unsafe proposals each failed on different worlds.
The follow-up test checks the identities of those worlds. The stale
observation, clarification and receipt examples also passed. This is a
construction check on a hand-specified case. There was no physical action.

From the repository root, run the following with standard Python.

~~~sh
python experiments/delayed_contract.py
python -m unittest discover -s tests -p test_delayed_contract.py
~~~
