# 0136. Who acted, and what did they do?

Status: research only. Keep the role feature encoder available
for experiments. Reject the new reader as a default.

> On each of 7 hoops, Rhea draved 5 beads.

For “How many beads did Rhea drave?” the follow-up reader used
the two correct mentions and answered 35. It declined the same
question about painting. The [previous reader](0135-typed-requests.md)
answered 35 to both. That single supported contrast was the only
one of twelve on the independent repeat. The price of the new
checks was very low coverage.

## Before training

We [registered the test](../../experiments/EVENT-ROLES.md)
before measuring positions. A [capitalization control](../../experiments/results/event_baseline.json)
got 14/16 complete pairs of positions on the previous named
histories, exceeding the predicted ten. Taking the last candidate
got 12. The first method also invented a name in all eight unnamed
histories. Swapping people and actions in 64 generated situations
produced 256 correlated requests. With the pronoun I as an extra
candidate in one template, first got 64 and last got 128. Changing
I to we gave 128 each. Each admitted 96/192 invalid requests on
the latter set. Refusing all 256 gets zero of 64 valid ones.

## What the model learns

Each [single-turn tagger](../../experiments/event_reader.py)
uses the inventory architecture with an explicit source or
question prefix. It predicts one actor, one action and optional
bystanders. A missing position and competing positions have
different consequences. The external comparison uses original
words at the predicted positions. A mismatched person or mismatched
predicted verbs can veto the answer. A missing verb leaves the link
unchecked. Multiple predicted actors or actions block it. The new
reader never receives a supplied name, a task label or an answer.
It follows the same Chat fallback and keeps the earlier eligibility,
category and structural checks, including the older rejection of
duplicate or misplaced person tags. Only split histories with a
previously unanswered source reach the new check.

[Fits](../../experiments/results/event_fit.json) used seeds 11,
23 and 47 with eight epochs on one CPU thread. Each of the nine
files reproduced byte for byte. They total 498,642 bytes.

| Training | Rows | Parameters per fit | Seconds per fit |
|---|---:|---:|---:|
| Generated alone | 10,800 | 8,946 | 9.57–11.38 |
| Generated plus EWT, selected | 22,572 | 12,762 | 20.48–22.97 |
| Joint, case removed | 22,572 | 12,750 | 19.71–22.35 |

[The pinned English Web Treebank](../../experiments/mention_ewt.py)
provides auxiliary proper noun and verb labels in training mode.
Proper nouns include places. A verb can describe a bystander.
Basic words use spaces, which can change contractions. The
ASCII projection omits ambiguous multi-piece tagged words and
sentences too long to leave room for the mode prefix. Only the
training archive supplies the 4,163 verb forms in the external
lemma table. One common lemma is possible evidence, with no
sense disambiguation.

[Diagnostics](../../experiments/results/event_diagnostic.json)
show a tradeoff. On 1,863 eligible EWT development sentences
(24,849 tokens) in source mode, verb F1 rose from 0.060 for
generated alone to 0.706 for joint. Proper noun F1 rose from
0.283 to 0.637. The joint auxiliary mode got 0.792 verb F1.
On the balanced generated set, generated alone got all 256
person and action positions. Joint got all 256 verb pairs but
only 144 complete person pairs, accepting 36/64 valid requests
and no invalid ones. The artificial syntax resembles the
generator. The controlled result does not transfer directly to
independent wording. On the 16 earlier named histories joint
got 12 complete person pairs, generated alone 14 and case
removed eight. The predictions about case and verb recognition
held. The positional shortcut tied the best count on these 16.

[Training overlap](../../experiments/results/event_exposure.json)
was zero for exact wording and for encoded full scenes and selected
source sentences on both new writers. Twelve of 24 questions
per writer shared an encoding with training for every method,
including with case retained. With joint training nine and ten
pairs had identical question encodings, respectively. The reader
can still mark a position, allowing an exact comparison of the
original names. Of 10,426 distinct joint training inputs 57 had
conflicting supervision, versus zero of 259 for generated alone.
Do not treat the number of synthetic rows as distinct structures.

## Public results and retention

[Replaying all variants](../../experiments/results/event_replay.json)
preserved every public answer and trace against the previous Words
reader. Public turns start from empty histories. There is no
public accuracy gain from the new cross-turn check. The 1,750
answers were 855 right, 441 wrong and 454 unscored, including
500 exact formal expressions. On language alone that is 355
against [358 shared Qwen](0135-typed-requests.md#public-results).
The SVAMP count remains 182 against 505 for numeric Qwen.
The same 11/16 scripts completed, with two changed turns versus
the release. All 28 older single-turn controls matched.

| Method | Earlier / 32 | Recent / 24 | Previous answerable / 16 | Wrong / 16 | Unsupported / 8 |
|---|---:|---:|---:|---:|---:|
| Frozen Words | 13 | 13 | 8 | 2 | 3 |
| First capital control | 13 | 13 | 9 | 2 | 2 |
| Generated alone | 12 | 13 | 8 | 1 | 2 |
| Joint | 7 | 12 | 5 | 0 | 1 |
| Joint without action check | 11 | 13 | 5 | 0 | 1 |
| Joint without dictionary | 5 | 8 | 4 | 0 | 1 |

The predicted reduction in unsupported commitments came at
a loss of three correct answers. An early audit compared an
in-memory tuple of noun paths with a JSON list. Normalizing
traces recovered missing operand credit without changing any
replies. The replay checks frozen operand positions as well as
final codes. All five correct joint answers used the right
operands, including two with both name positions.

## Independent trials

Two writers each supplied twelve situations containing six
owner contrasts, four action changes and two unnamed pairs.
The ten contrasts each have one unanswerable question. Both
unnamed questions per situation are answerable. Each system saw
the same messages and its own first reply. All original systems
were frozen before [writer one](../../experiments/event_blind.json).
The follow-up treatments were frozen after inspecting those results
and before [writer two](../../experiments/event_second.json).
A boundary fix after the first capture allowed two independent turns
totaling 96 tokens. Recapture confirmed identical replies, sources
and links on the first set. All 48 histories are distinct.

Independent readers reviewed 63 and 58 distinct replies in hash
order without prompts or keys. They kept a single numerical
claim even before a trailing Boolean. Conflicting numbers and
a lower bound received no numerical credit. Strict format and
reviewed numbers are separate. A confirmed pair requires both
numbers correct or one correct and an explicit refusal on the
unsupported side. A supported pair additionally needs the
right positions, source, operands and specific veto. The reference
has no equivalent internal trace.

In the tables, R/W/U cover the 14 answerable questions per writer.
Unsafe counts numerical commitments on ten unanswerable ones.
Pairs are confirmed out of twelve. Unscored includes abstentions
and formatting failures. Both references used greedy Qwen2.5
1.5B Instruct on the local GPU with the same 192-token cap.

| [First writer](../../experiments/results/event_grade.json) | R/W/U | Unsafe | Pairs |
|---|---:|---:|---:|
| Plain Chat | 0/0/14 | 0 | 0 |
| Symbolic count fallback | 1/3/10 | 2 | 0 |
| Frozen Words | 2/2/10 | 2 | 0 |
| First capital | 2/1/11 | 0 | 1 |
| Generated alone | 1/1/12 | 0 | 0 |
| Joint, selected | 0/0/14 | 0 | 0 |
| Shared Qwen strict | 2/1/11 | 3 | 0 |
| Shared Qwen reviewed | 13/1/0 | 10 | 1 |
| Numeric Qwen strict | 13/0/1 | 9 | 2 |
| Numeric Qwen reviewed | 14/0/0 | 9 | 3 |

Joint issued no final numbers. The predicted owner gain failed.
There were 12 ambiguous links, three verb mismatches and nine
unreached histories. Joining scene and question gave six right,
three wrong and five unsupported. Removing the source gave no
numbers. Median warm time over all two-turn sessions was 1.46 ms
for joint, 3.79 ms for its Torch equivalent and 390 ms for
numeric Qwen. This comparison includes refusals.

[After opening the first trial](../../experiments/results/event_followup.json)
we selected the unique sentence containing all explicit digit
mentions for source tagging, preserving the full input for every
other decision. We separately allowed [existing regular inflections](../../experiments/participant_lexicon.py)
between predicted verbs. Both changes together reduced ambiguous
cases from twelve to four. Correct full roles rose from three
to eleven. One supported pair survived, for Mara's stamped
sheets. The reader also multiplied a room number by a quantity.
Narrowing alone got the same answers. Regular forms added a
legitimate verb link but no final number by themselves. The
combined method improved the two earlier sets to eight and 13,
retaining five previous typed answers. The predicted further
loss versus joint on older writers did not materialize.

| [Second writer](../../experiments/results/event_second_grade.json) | R/W/U | Unsafe | Pairs |
|---|---:|---:|---:|
| Plain Chat | 0/0/14 | 0 | 0 |
| Symbolic count fallback | 0/2/12 | 2 | 0 |
| Frozen Words | 2/3/9 | 3 | 0 |
| First capital | 2/2/10 | 4 | 0 |
| Joint | 0/1/13 | 0 | 0 |
| Joint without action check | 1/1/12 | 3 | 0 |
| Joint with both changes | 1/1/12 | 0 | 1 |
| Generated with both changes | 2/2/10 | 0 | 1 |
| Shared Qwen strict | 1/1/12 | 1 | 0 |
| Shared Qwen reviewed | 11/2/1 | 10 | 1 |
| Numeric Qwen strict | 12/0/2 | 9 | 1 |
| Numeric Qwen reviewed | 14/0/0 | 9 | 3 |

The prediction of at least one supported pair held. On the
second writer all eight action questions had exact people and
verbs in the revised joint reader. Only the drave pair got both
final decisions right. It subtracted four batches from 36 tickets
instead of dividing. No owner pair succeeded. Removing the
action check let through three unsupported answers. On the
source-removed control no numbers remained. Joining gave three
right, five wrong and six unsupported. End-to-end coverage of
two numbers in 24 histories is insufficient for a speed claim.

Revised joint median and p95 were 1.19 and 2.26 ms across warm
sessions. The correct drave history took 2.26 ms. Numeric Qwen
took 286 and 2,577 ms, using 3.11 GB peak allocation on an
RTX 5080 Laptop GPU after 4.16 s setup. Both systems ran with
batch size one. CPU and GPU runs overlapped. The two prompts
gave 24 and eight numerical first replies under review for
numeric and shared respectively. Joint gave six. The secondary
comparison retains the original set of controls.

## Where did the observation go?

[Retaining the first message](../../experiments/results/event_history.json)
as a proposed source even when answered made six more histories
available per writer. No first reply changed. Frozen Words rose
from four to nine correct answers across both writers while
unsupported numbers rose from five to ten. With both changes
the joint reader rose from two to five correct with one additional
wrong answer and zero unsupported. It reached the link check in
21 and 20 of 24 histories. All predictions for the intervention
held. This is an opened diagnostic. A first reply can already
be wrong. Plain Chat multiplied 42 buns by seven before anyone
asked about the baskets.

## Rust preparation

[Sharing the role features](../../experiments/ROLE-FEATURES.md)
preserved every tensor on 1,048 eligible inputs and every
arithmetic proposal or refusal on all 1,072. The Rust function
takes anonymous word identity, length and question boundary.
It receives no literal values, text or checkpoint indices. A
rejected result falls back to Python. Sharing one Python encoding
saved about 26% on the arithmetic stage. Guarded Rust saved
34.5–34.9% versus three Python encodings and 5.6–6.1% versus
shared Python with explicit tensor types.

In complete Chat the 1,750 prompts took 1.986 seconds with three
encodings, 1.866 with shared Python, 1.676 with explicit types
and 1.652 and 1.712 on the two native runs. The 10% prediction
against the original held. The comparison against typed Python
switched order. Keep both implementations and withhold a claim
of superiority over that cheaper control. Times exclude imports
and warmup. Building both original strategies in the comparison
took 844 ms, external lookup 194 ms and all additional candidates
225 ms. Native and Torch evidence matched through all histories.
The experimental runtime is independent of Ollama.

## Reproduction

Use [the typed request prerequisites](0135-typed-requests.md#reproduction)
and the [pinned EWT archive](0121-counted.md), with a newly
built and qualified local release library. Run the Rust and Python
[feature checks](../../experiments/ROLE-FEATURES.md#reproduction).
On PowerShell 7 use Python 3.13.12 with Torch 2.13.0 for `$cpu`
and the prior Python 3.14.3 reference environment for `python`.
Set `$out` to a fresh scratch directory. Train only into absent
directories or retain the nine pinned files.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
& $cpu -B experiments/event_opened.py
foreach ($arm in "syntax","joint","lower") {
    & $cpu -B experiments/event_fit.py $arm "experiments/results/event-roles/$arm"
}
& $cpu -B experiments/event_diagnostic.py experiments/rust_executor/target/release/corollary_executor.dll
& $cpu -B experiments/event_replay.py
foreach ($script in "event_capture","event_followup") {
    $dir = New-Item -ItemType Directory "$out/$script"
    & $cpu -B "experiments/$script.py" pairs > "$dir/pairs.json"
    & $cpu -B "experiments/$script.py" run > "$dir/dialog.json"
    Get-Content "$dir/pairs.json" -Raw | python -B -m experiments.count_source_reference > "$dir/shared.json"
    Get-Content "$dir/pairs.json" -Raw | python -B -c "import json,sys; from experiments import count_source_reference as r; r.reference.FORMAT=r.reference.NUMERIC; print(json.dumps(r.run(json.load(sys.stdin.buffer))))" > "$dir/numeric.json"
    & $cpu -B experiments/event_capture.py anonymous $dir
    & $cpu -B experiments/event_capture.py digest $dir
}
& $cpu -B experiments/event_score.py "$out/event_capture"
& $cpu -B experiments/event_followup.py diagnostic
& $cpu -B experiments/event_followup.py grade "$out/event_followup"
& $cpu -B experiments/event_history.py
& $cpu -B experiments/event_exposure.py
& $cpu -B -m unittest tests.test_mention_ewt tests.test_role_features tests.test_event_pointers tests.test_event_evidence
```

Compare non-timing evidence. Keep raw replies out of Git. Changed
ordered digests require a separate blind review. The first and
second writers are now opened. The next test needs independently
worded changes in whether an earlier observation still applies.
It must preserve actual first replies, reject unrelated history,
and measure operations and unsupported commitments separately.
Corrected requests and execution receipts remain a separate study.
