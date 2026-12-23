# 0191. Can the same session handle noun phrases, exchanges and a short follow-up?

[The first blind test](0190-live-session.md) is now open. Keep
its twelve histories and the original wrappers. Do not train on
their keys. Extend the pinned Open English WordNet projection with
all direct verb hypernyms. A lexical proposal may use an immediate
specialization of a selected acquisition or exchange relation.
Keep the exact synset and the parent that licensed it. No sentence
templates, named-entity list or new English phrase handlers. Retain
the guard on rejection, relinquishment and an unrelated operation.
Check an intervening nominal or determiner against EWT. Preserve
the original addresses of both the repeated and omitted material.

Use a previous verified conditional reading to resolve a short
question about the other owner. Change only the target, revisit
the disputed links and recompute both consequences. Require a
single named owner, closed grammatical context and an unmodified
prior reading. A temporary branch, new premise, correction, reset
or unsupported question must break that inheritance. No speculative
fact changes. Test subject reversal with different and equal
amounts. Compare the same inputs with the previous executable.

Predict nonzero recovery on the now-open histories with at least
one short follow-up, no loss of the twelve earlier calculations,
and continued difficulty with coordinated quantities sharing a
single unit, implicit references and report authority. Repeat the
real four surfaces on new conversations requested only after the
code freezes. Count every deferral and wrong number. Seek at
least one fully correct new two-question sequence, with a unique
name change and identical other premises. Keep a separate broad
stratum, an always-defer baseline, dropped-source checks and
trace identity. Preserve every reported miss.


## Frozen result — four recoveries, zero new calculations

At `bb89000`, repeating the first test after opening the examples
recovered four of 32 numbers. Mila's eight stamps buy six badges.
“And Omar?” now reuses the question and cites its original turn
as well as the new name, giving nine badges. Elena's calculation
yields ten seedlings and Anika's gives twelve peaches. All twelve
earlier demonstration calculations still worked. There was no
recovery of the three required two-reading questions. A preliminary
reader reused the ten after a possible tray exchange, when six
were expected. The frozen code withholds and asks for assignments.
It still cannot reason through that change.

The fresh test **failed**. A separate author with no repository
access in the task wrote [twelve more dialogues](../../experiments/live_session/second.json)
after the implementation commit. The first six specified a rate
and two parallel labeled amounts and owners, with a full question
and a short change of name. The other six permitted unrestricted
language and multiple changes. We sealed the actual live replies
before opening the [separate key](../../experiments/live_session/second-key.json).
The author used another session of the same model family.

| Group | Turns | Correct / required numbers | Wrong numbers | Two-reading questions / needed | Defer | Visible CLI agrees with Rust |
|---|---:|---:|---:|---:|---:|---:|
| Original demonstrations | 82 | 12 retained | 0 | includes repeated prompts | 21 | 65 |
| First test, now open | 80 | 4 / 32 | 0 | 0 / 3 | 56 | 35 |
| New parallel histories | 43 | 0 / 18 | 0 | 0 / 1 | 19 | 38 |
| New unrestricted histories | 39 | 0 / 15 | 0 | 0 / 1 | 39 | 0 |

Always deferring ties every fresh positive and the three fresh
withhold controls. The four new clarification turns include two on
fully specified openings. One asks for assignments when sources
conflict, without actually carrying both readings. No positive
credit for any of these. No new history was solved. There were
zero native writes. The author's key leaves the bare choice
unscored in the first history. It did not elicit a calculation.

The [decision sequences and timings](../../experiments/live_session/followup.json)
use the [same replay](0190-live-session.md#replay-and-rollback)
with each input file separately. Both live POST paths matched the
direct client's text, state and evidence on all 244 turns. The new
82 turns took 1.038 / 22.452 ms at p50 / p95 for Chat Completions
and 1.158 / 17.693 ms for Responses. Median process time per
history including startup was 315.762 ms direct and 569.493 ms
for plain chat. Server startup took 7.365 s. This measures mostly
deferrals, with overlapping validation work and possible prefix
cache reuse. No LLM performance claim.

## What changed

The [projection](../../scripts/ordinary_native.py) now includes
direct hypernyms. Its 101,336 UTF-8 LF rows occupy 2,035,198 bytes,
SHA-256 `830c1295290230eb0d4784e609886994050822459ac513d3a8956cd3f7980350`.
A verb witness records its span, sense and optional parent. A 90%
share of EWT occurrences supports intervening nominal tags and
closed-class follow-ups. This is a structural threshold and has
no calibrated probability interpretation. The old and new
[session decisions](../../experiments/rust_executor/src/session.rs)
are symbolic with external lexical and corpus evidence. They
involve no new neural fit or text generation.

A second check exposed a boundary error. After twelve deferrals
the CLI silently discarded earlier reports. It now returns the
same limit message as each HTTP 400 `invalid_message`. We sent
twelve greetings, another question, reset, and a greeting to
all three. All rejected turn thirteen and recovered on reset.
This limits long historical conversations on the qualified CLI too.
Withdraw the route with `python scripts/ordinary_native.py --disable`
and restart to restore the previous ordinary chat.

For diagnosis after opening the second key, we ran the library
`Prepared::parse` and full link review on each of the six initial
four-turn prefixes. All six yielded the keyed value upstream.
This diagnostic omits the final predicate and context checks.
A repeated input unit can trigger a spurious dispute, for example
in “How many scarves can Rosa make from her skeins?” Some verbs
also lack a positive ownership or rate witness. Accepting every
upstream number would undo the safeguards on rejected possessions
and destructive questions. Check the disputed reference itself.


The independent grading pass agreed on every numerical outcome,
missed dispute and negative control. Repeating the traced prompt
comparison against `a265d49` confirmed 244/244 native traces,
138/244 identical visible replies, 106 historical fallbacks and one
reset shared with historical chat. The 16 protected runner, cookie
and van turns were identical to the old checkout. Historical Python
still supplies the runner and 16-egg answers, misses the 12-cookie
hypothetical and does not resolve the van. On the opened Bob
dispute two report IDs survived, a bare label selected one, and
the same citation governed the next question about Alice. A wrong
label preserved both, as did an irrelevant interruption. The
separate temporary assignment expired after one question.
No correction inference or broader authority claim follows.
