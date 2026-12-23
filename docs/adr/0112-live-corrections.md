# 0112. The same four messages, one at a time

**Keep normal chat unchanged.** On 128 fresh sessions the augmented
reader answered 20 correctly and Qwen2.5-1.5B-Instruct answered
86 under a strict one-number test. Independent review of the
actual words brought the reference to **111** and left the
candidate at **20**. No candidate completed all eight questions
for any story. The reference completed six after review. Faster
turns do not close that gap.

[Registered comparison](../../experiments/owner_replay/LIVE.md) ·
[Conversations](../../experiments/owner_replay/live_blind.json) ·
[Key](../../experiments/owner_replay/live_keys.json) ·
[Scores and disputed answers](../../experiments/results/live_corrections.json) ·
[Opened control](../../experiments/results/live_support.json)

## Omar's album

> I counted 17 stamps in Omar's album.
>
> I went through Theo's album and found 23 stamps in all.
>
> I miscounted. That album contains 28 stamps.
>
> How many stamps are in Omar's album?

The intended answer is 17. Present the same two observations in
the opposite order and the answer becomes 28. Substitute “I bet
that album could easily fit 28 stamps.” for the correction and
Omar still has 17 in either order. Also ask about Theo. The
augmented reader said it lacked a confirmed count for Omar on all
four variants. Qwen gave all eight answers correctly after review.

The [earlier comparison](0111-quantity-repairs.md) supplied a
policy and a joined prompt to the reference. Here the
[runner](../../experiments/owner_replay/live.py) uses four user
messages and four assistant replies in sequence for each system.
The reference sees the previous replies it actually gave. Chat
uses its normal memory and the injected reader sees only messages
that reach it. No extra system instruction, setup hint, retry,
Ollama fallback or benchmark selector. Qwen uses its own default
chat template with greedy decoding and up to 192 new tokens per
turn. The offline readers are frozen. The only change from the
prior experimental setup is how we test them.

One independent writer, a separate keyer and 16 new stories.
Each has two orders, two continuations and two questions asked
from separate fresh histories. Only one continuation changes a
quantity. Eight stories correct the last observation implicitly,
eight name the owner. Half of each group use present counts, the
rest capacities. In case 5 the keyer took “I read the tag wrong”
to correct the most recent fact. Only Ken's observation explicitly
mentions a tag. We retained the ambiguity. No masked duplicate
of the 64 new statements and continuations appeared in the 296
edit training rows. Similar constructions can remain. All 768
sessions finished before the keys were used for scoring.

## What actually came back

The [first score](../../experiments/owner_replay/live_score.py)
looks for one unsigned integer token in the final reply. It
accepts surrounding prose. A wrong numeric answer counts as
wrong. Everything else, including a cut reply, stays unscored
and in the denominator. Orders require four answers, stories
require both orders. Timings cover all four turns.

| System | Right | Wrong | Unscored | Coverage | Orders /32 | Stories /16 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain Chat | 0 | 0 | 128 | 0% | 0 | 0 | 0.173 / 0.272 |
| Fallback without edits | 20 | 10 | 98 | 23.4% | 0 | 0 | 0.454 / 0.634 |
| Original edit reader | 13 | 11 | 104 | 18.8% | 0 | 0 | 0.930 / 1.660 |
| Augmented, selected in advance | 20 | 10 | 98 | 23.4% | 1 | 0 | 0.919 / 1.766 |
| Require directness on edit too | 20 | 10 | 98 | 23.4% | 0 | 0 | 0.918 / 1.801 |
| Qwen strict | 86 | 9 | 33 | 74.2% | 8 | 1 | 5,865 / 11,723 |
| Qwen reviewed | 111 | 14 | 3 | 97.7% | 17 | 6 | same run |

Two separate agent reviewers each read 198 unique user-context
and final-reply combinations, mixed by hash. They saw no system
names, keys or earlier assistant messages. Style may still reveal
the respondent. One reading per example gives no estimate of
reviewer agreement. They extracted what each reply actually
answered, without solving the problem. The [reading list](../../experiments/owner_replay/live_readings.json)
is bound to the exact response set. All 30 changes affected the
reference. They include repeating the answer twice and spelling
out a number. The strict score can also accept a mention without
an answer. The public result includes each disagreement, its final
text and the story and question indices. Entry 195 uses 43 despite
an inconsistent aside. Keep both measures.

On the 30 questions where the candidate returned a number, Qwen
got 17 strict and 25 reviewed. Selecting those questions after
the fact favors the candidate. On the remaining 98, Qwen got
86 after review. This is a coverage diagnostic. It cannot
establish performance at a fixed confidence threshold.

The augmented reader got ten of 32 changed slots right. For
the untouched party on those corrections it gave two wrong
numbers and left 28 unscored. Qwen after review got 29 changed
slots right, three wrong numbers on the other party and two
unscored there. Qwen's strict score shifted from 24 to 22 on
implicit stories when order reversed, and from 19 to 21 on named
ones. The direction held after review (28 to 27 and 27 to 29).
That is two small differences on eight stories each.

Given the prior slots and question identity, never changing
yields 96/128. Always editing the last fact gives 80 and copying
the latest number gives 32. All three complete zero stories.
They do not interpret any questions. The earlier public and
script [retention check](../../experiments/results/compact_public.json)
still applies to the frozen candidates. All 1,750 outputs match
the default, including wrong and missing answers. No previously
passing script was lost. Four turns in failing scripts still
differ for the selected candidate.

## What blocked the answer?

The [opened probe](../../experiments/owner_replay/live_probe.py)
reproduced the selected candidate's full transcript digest and
both older final-answer digests. The property reader found numbers
in all 32 initial statements. This says nothing about property
accuracy. The endorsement model accepted only six of those lines.
It accepted both lines in just **one of sixteen** stories. Some
lines report a source, so acceptance of all 32 is not a target.

Bypassing that model for both editing and answering recovered
42 previously unscored answers and introduced 12 new wrong
numbers. Six prior hits and two wrong numbers became unscored.
The net score was 56 correct, 20 wrong, 52 unscored and still
zero complete stories. The earlier detour and assent comparisons
fell from nine and six complete pairs to two and two. They use
the earlier proposal score. In the primary test adding edits to
the fallback fixed two answers and broke two. The current weak
point precedes revision.

**Next decision.** Teach and test the source of a claim with the
same first-person framing across direct counting, reports,
denials, conjectures and corrections. Separate who observed the
quantity from who is talking now. Hold the object constant and
reverse the roles. Evaluate an independent writer and trace each
rejected observation before asking a model to repair it. Leave
the current tests open for regression only.

## Cost and repeatability

One pass with concurrent verification. Candidate order rotated
across sessions. All five CPU sessions together took 272 ms to
initialize, using one Torch thread and qualified Rust expressions.
A reset between sessions was outside the timer. Median and p95
exclude the first session. Totals include it. The augmented
reader took 0.142 seconds for 128 sessions, or 7.09 ms per strict
hit. Plain chat never produced a numeric answer. The reference
loaded in 4.40 seconds after file checks and used 3.19 GB peak
allocated GPU memory. Its sessions took 795.31 seconds, or 9.25
seconds per strict hit and 7.16 per reviewed hit. It re-encoded
history on each call and emitted 12,369 final-answer characters
plus 144,856 setup characters. Twelve second, twelve third and one
final reply reached the token cap. Timings describe these local
implementations. They do not compare optimized inference servers,
equal output lengths or hardware efficiency.

Use the [correction dependencies and interpreters](0111-quantity-repairs.md)
and PowerShell 7.4 or later. Save private raw logs outside the
checkout. The output order is story, original then reversed,
a then b, first then second question. Indices in disagreement
records are zero-based except the story ID. `+`, `-` and `?` in
the result mean right, wrong and unscored.

```powershell
$logs = Join-Path ([IO.Path]::GetTempPath()) ("live-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $logs -ErrorAction Stop | Out-Null
& $py -B -m experiments.owner_replay.live chats > "$logs/chats.json"
python -B -m experiments.owner_replay.live reference > "$logs/reference.json"
& $py -B -m experiments.owner_replay.live_score $logs --anonymized "$logs/review.jsonl"
& $py -B -m experiments.owner_replay.live_score $logs
& $py -B -m experiments.owner_replay.live_score $logs --review
& $py -B -m experiments.owner_replay.live_probe
& $py -B -m unittest tests.test_live_replay
```

`--review` requires identical final texts and contexts. On changed
output, retain the new strict result and collect fresh independent
readings. Never transfer the old judgments by position alone.
