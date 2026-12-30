# Which parts answer a message?

The [capability inventory](CAPABILITIES.md) maps earlier releases
to current chat and compares complete configurations. This page
records individual readers and the checkpoints each study requires.

Start with `python chat.py`. You can follow a calculation with
“Why?” or clear conversation state with `reset`. Open conversation
through `--local` is optional. All Corollary results on this page
use the offline path. A separately prompted local Qwen model serves
as a reference only.

| Path | What runs | What the measurements allow us to say |
|---|---|---|
| Plain chat today, and both APIs | One Rust session: reports, rates, scaling, lists and word problems. A few Python skills remain behind plain chat | [ADR 0234](adr/0234-several-readings-one-answer.md) has the newest scores. |
| Plain chat, v0.28.0 | Conversation state, exact expressions, rates and the word-problem networks since removed | [517/1,750 public answers](RELEASE-v0.28.0.md), of which 500 are formal expressions. |
| Plain chat with qualified Rust, v0.28.0 | The same features and decisions with optional native expression and quantity execution | [All 1,750 outputs and 16 scripts matched](adr/0089-native-quantity.md), including known failures. Median warm reply about 0.62 ms. |
| `python chat.py --participants --compare` | The optional participant reader, vocabulary lookup and explanation | [Native inference](adr/0093-native-people.md) cut total time across 2,544 replies from 13.42 to 11.43 seconds. Some replies never used the reader. |
| Experiments through the same Chat interface | Competing owner, inventory and stance readers supplied by the evaluator | [A better answer after a denial](adr/0105-endorsement.md) and substantial losses elsewhere. No default promotion. |
| Separate studies | Supplied premises, controlled questions, raw word problems and transfer | They test components. There is no automatic selection of whichever reader scores highest for a task. |

## A consequence, a source and a decision

If Jo says a box holds eight, the system needs to know who made
that claim before deciding whether to rely on it. The
[two-view test](../experiments/possibilities/README.md) supplies
that information. The [owner study](adr/0096-joint-reading.md)
asks whether the answer depends on the unresolved owner. Forty
complete pairs out of 45 with constrained inputs did not transfer
to [free wording](adr/0099-session-questions.md).

A case that can hold eight reeds may only contain three.
[Property training](adr/0101-inventory-properties.md) completed
9, 12 and 7 pairs out of 24 against three for Qwen and 13 for
a sparse classifier. The [next test](adr/0102-missing-combinations.md)
revealed wrong answers for combinations of familiar people and
objects. A reader needs a single observation supporting all the
requested details. Even then a [denial](adr/0105-endorsement.md)
can mention a perfectly plausible number. Tests keep the sentence
and the evidence behind the answer available separately.

## Which parts have moved to Rust?

The [build and rollback instructions](../experiments/rust_executor/README.md)
cover module qualification. Native execution is optional. The
default expression and quantity readers and the participant option
above have separate checks. In research trials the [question reader](adr/0100-native-addresses.md)
repeated all 9,432 outputs. It retried 28 close calls in Python.
Warm per-fit medians fell from 0.494–0.515 to 0.174–0.182 ms on
the repeat. The [stance panel](adr/0109-commitment.md) reduced
whole-history medians to 3.24–3.28 ms from 5.88–5.97 for batched
Python. Neither trial qualifies its language decisions for chat.

## What happens when I change my mind?

The experimental reader can follow “Dev's lufel holds 3 pins.”
and “Tara's lufel holds 12 pins.” with “I meant 18.” It can tell
you which statement changed and show both lines. Repeating the
owner's name in a longer correction can still make it see a
conflict. This is an [offline trial](adr/0111-quantity-repairs.md)
in the Chat interface. Plain chat does not load this candidate.

| Test | What improved | Why the candidate stays experimental |
|---|---|---|
| [English word problems](adr/0107-english-sources.md) | In chat, 517 to 565 correct public answers | 73 new wrong numbers and a lost schedule and undo script |
| [Frozen vector features](adr/0108-contextual-quantities.md) | Better operation selection with contextual quantities | One of 16 new signed pairs. Forcing answers added 31 hits and 317 wrong numbers |
| [Topics and speakers](adr/0109-commitment.md) | Ordinary word features got 9 and 6 complete pairs out of 24 against 1 and 1 for strict Qwen | Only 26 and 25 individual answers out of 48 were right. A [follow-up](adr/0110-acknowledgment.md) exposed false acknowledgments |
| [Corrections](adr/0111-quantity-repairs.md) | Adding examples of stable statements protected every initial setup on the matched test | Eight wrong edits on controls. Only 3 of 32 complete stories against 11 for prompted Qwen |
| [Identical turns](adr/0112-live-corrections.md) | A median 0.919 ms for four messages on the selected candidate | 20/128 correct and zero complete stories against 111 and six for Qwen after blinded review. Only six of 32 initial claims were accepted |
| [Who counted?](adr/0113-observer-roles.md) | The observer reader accepted 22 of those 32 initial claims and got 51/128 right. Rust preserved the new traces. | A denial turned into a conflict. The [vocabulary audit](adr/0114-observer-vocabulary.md) found that the reader receives identical input for “confirmed” and “denied”. |
| [Who approved the change?](adr/0116-verb-transfer.md) | External scores raised the number right from 52 to 60 on 128 sessions. | Only 12 also matched the object head, owner and source. Qwen got 91 right after review. |
| [What did we remember?](adr/0119-initial-facts.md) | Training on more varied wording located 20/36 speaker verbs separated from “I”, up from zero. | Only 4/32 opening facts had the right roles. The selected reader got 22/128 right and inserted eight bad assertions. Qwen got 90 right after review. |

New observer and judgment experiments can use a [single Rust vote](adr/0115-native-vote.md).
The same four replies took 0.67–0.73 ms at the median on the
two opened sets. The fallback uses the frozen Python voters.
[Reusing compiled laws](adr/0117-law-refresh.md) reduced reset time
to 0.54–0.58 ms while still checking all four files.
[Skipping unused forward states](adr/0118-forward-padding.md)
saved a further 9% of four-turn time on the opened judgment test.

These comparisons have different inputs and units of work. A
reader handed two accepted statements skips much of the hard
part of conversation. No experiment uses the identity of a
benchmark to select the best reader. Rejecting a replacement
leaves both the weights and their measurements available.

The [controlled replay](adr/0120-counted-or-container.md) identified
a training mismatch. An earlier position marks the tin that holds
the beans. The new task also needs the item being counted.

With [two noun positions](adr/0121-counted.md) the selected reader
found both nouns in 29 and 30 sentences out of 32 from two writers.
These are separate tests of single sentences. The spelling of
the modifier can still make the reader lose the counted item.

Training with [independent endings](adr/0122-balanced-items.md)
recovered 20/23 of the spelling failures and found 31/32 items
from another writer. On EWT development the same reader dropped
from 26 to 17 of 38. [Reusing reverse states](adr/0123-reverse-states.md)
reduced the median for two Rust votes by 17–18%.

In [four-turn conversations](adr/0124-item-histories.md) the
experimental pair of readers reached 56/128 against 77 after
review for Qwen. The candidate applied two of 32 approved changes.
Although 50 correct answers had exact support, six rejected
proposals entered memory. Keep the released readers in plain Chat.

Restoring [48 commitment labels](adr/0126-speech-authority.md)
helped earlier sessions. On 32 new pairs, 11 had both votes
correct and 13 had both attempts correct after the guard. The
sparse classifier passed 19 and 21 respectively.

[Signed word features](adr/0128-lexical-authority.md) recovered
2/16 four-way contrasts. [Reversing two subjects](adr/0129-judgment-addresses.md)
during training gave 8/16 complete stories on two additional
writers. Predicting who judged the claim and which verb they
used gave 7 and 5. The address reader still offered numbers for
four missing observations. [Faster Rust qualification](adr/0127-qualification-reuse.md)
saved 122 ms in a six-fit test, with no warm speed change.

The [experimental inventory reader](adr/0132-inventory-context.md)
got two of 32 independent counts right, three wrong and left
27 unscored. It lost both right answers when the question came
later. A [Rust backend](adr/0131-inventory-native.md) cut inference
cost while keeping the same errors. An [adjacent-turn trial](adr/0133-source-counts.md)
recovered 17 answers and got six of 24 on a new writer at
the cost of 99 new wrong public numbers. [Using the learned
phrase boundaries](adr/0134-noun-boundaries.md) raised six to
13 on the second writer but fell from 17 to ten on the first.
No default promotion.

The [typed request reader](adr/0135-typed-requests.md) got
355/1,250 public language answers, three below shared Qwen.
On independent conversations it got 8/16 answerable questions
right and gave three unsupported numbers. Numeric Qwen got
13/16 on blind review and gave eight unsupported numbers.
The new Rust panel matched every recorded decision. The reader
missed both name positions together on every named question.

The [separate role readers](adr/0136-event-roles.md) recovered
12/16 earlier named histories at the position level. They found
no correct final numbers on the first fresh set. A revision
distinguished “drave” from “paint” on an independent repeat but
gave just two numbers on 24 questions. Sharing arithmetic input
preparation in Rust preserved public replies, with similar total
time to sharing explicitly typed Python tensors.

The [observation experiment](adr/0137-observations.md) recovered
three exact answers from nonadjacent messages. On the same 32
histories, exact token overlap with the existing arithmetic models
matched the numeric reference on 18/22 supported questions. It
also answered 9/10 unsupported questions. The new learned reader
made two unsupported claims and got just four answers right.
One old correction now repeats an obsolete result. These readers
remain experiments.

The [inquiry study](adr/0138-inquiry.md) got 11/26 on 40 fresh
histories while cutting unsupported answers from ten to three.
It still misread “altogether”, treated a hypothetical as real and
calculated on remarks. All 66 script replies held, including old
failures. Six alternating passes through the same histories took
24.2% less time using Rust for admission. No change to plain Chat.

With the [operation reader](adr/0139-turn-programs.md), a new
loom that weaves 56 scarves a day versus eight for the old one
produced the right answers for both the difference and the ratio.
This was the only success in 15 pairs varying the calculation on
the same evidence. The earlier reader solved seven. Rust saved
21.9% on six complete passes. Plain chat still uses neither
experimental reader.

For [competing quantities](adr/0140-binding-quantities.md), the
reader correctly applied two different hourly rates to a six-hour
kiln rental. It missed all eight changes expressed in words alone.
Across 40 supported questions it improved from 10 to 15 hits,
below 24 for Qwen instructed to wait. Rust saved 21.7% in repeated
whole sessions. This is an offline comparison.

The [current-turn reader](adr/0141-current-requests.md) suppressed
415 premature numbers on split public problems. On 28 new
solvable requests it got two right and missed 13 requests outright.
Replacing the request decision alone cannot justify a default
change. Ordinary Chat retains the earlier behavior.

The [guarded Rust scorer](adr/0142-program-availability.md)
accelerates the three linked arithmetic fits in the offline
comparison. Complete replay wall time fell 12.4% without answer
changes. The [share reader](adr/0143-personal-quantities.md)
answered the original 12-cookie follow-up with three eggs.
It got 6/24 fresh share questions right and missed all four
genuine recipe edits. Ordinary Chat still has no offline
share reader.

The [follow-up reader](adr/0144-role-queries.md) identified
16/24 requested people and gave four right personal answers.
The Rust trial reduced median session time from 2.27 to 1.05 ms.
It retained the same unsupported and unsolicited answers.

The [ratio experiment](adr/0145-legal-roles.md) reuses the
frozen quantity model. Rust reduced its extra work but the
reader still missed every rate with the divisor first.

The [joint arithmetic reader](../experiments/PLANS.md)
gave 15/36 single answers and no correct continuations on an
opened repeat. Guarded Rust reduced warm replay time by 38%.
The candidate lost 23 public answers and remains experimental.

The [longer assignment experiment](../experiments/CLAUSES.md)
combined both Rust readers and cut median warm replay time
by 56.6%. It got 19/48 answerable histories right, ahead of
10 and 11 for the two reviewed Qwen prompts on this set.
It still missed every correction and gave a number on ten of
twelve questions lacking evidence. Earlier shares regressed.

The [unseen-name reader](../experiments/PEOPLE.md) gave no
unsupported numbers on 24 unknown shares but missed every
personal answer. Supplying both allocations recovered 16/24.
Rust saved 59.4% on the same 72 histories.

## Reproduce the 286 post-freeze weights

[Download and verify the v0.29.0 ZIP](CHECKPOINTS-v0.29.0.md#install-and-verify).
The [replay instructions](CHECKPOINTS-v0.29.0.md#replay-whole-conversations)
also identify earlier dependencies and three local concept fits.

Run `python -B -S -m experiments.check_assembled_assets` to verify
the entire installed collection against its training records.
See [archive preflight](adr/0154-asset-inventory.md) for how to
build and verify a local candidate. Three matching unlinked
control pairs account for 286 paths and 283 distinct hashes.
Use `--check-0154-zip` for the original 277-file preflight and
`--check-0155-zip` for the subsequent 283-file preflight.

The twenty-eight sets total 20,069,136 bytes. The size
excludes encoder downloads, reference weights and source datasets.
These files are separate from the [57 released checkpoints](CHECKPOINTS-v0.28.0.md).

| Set | Files | Bytes | Rebuild and verification |
|---|---:|---:|---|
| Owner, question and property | 21 | 1,290,102 | Commands below |
| Amount roles and frozen readouts | 28 | 3,673,812 | [Two-interpreter build](adr/0108-contextual-quantities.md) |
| Evidence for a claim | 27 | 282,471 | [Masked sentences](adr/0109-commitment.md) |
| Quantity corrections | 3 | 219,759 | [Independent edit classifiers](adr/0111-quantity-repairs.md) |
| Observer and owner | 6 | 270,696 | [Three word and three shape readers](adr/0113-observer-roles.md) |
| User and other judgments | 3 | 135,348 | [Three word readers and a separate external vocabulary](adr/0116-verb-transfer.md) |
| Opening facts | 9 | 406,044 | [Three seeds each for context, modifiers and both](adr/0119-initial-facts.md#reproduction) |
| Counted item and container | 15 | 676,740 | [Project, EWT, joint and two modifier conditions](adr/0121-counted.md#cost-and-reproduction) |
| Independent endings | 6 | 270,696 | [Project and joint](adr/0122-balanced-items.md#reproduction-and-cost) |
| Authority of an observation | 9 | 406,044 | [Collapsed, restored and no address loss](adr/0126-speech-authority.md#reproduction) |
| Signed vocabulary and paired lessons | 18 | 812,088 | [Three lookups with and without new examples](adr/0128-lexical-authority.md#reproduction) |
| Speaker and predicate | 9 | 406,044 | [Extra lessons and two address treatments](adr/0129-judgment-addresses.md#reproduction) |
| Quantity and category | 9 | 439,314 | [Repeated, diverse and masked contexts](adr/0132-inventory-context.md#reproduction) |
| Request and owner | 3 | 201,990 | [Three independent seeds](adr/0135-typed-requests.md#reproduction) |
| Person and verb | 9 | 498,642 | [Generated, joint and lowercase fits](adr/0136-event-roles.md#reproduction) |
| Observation support and program | 12 | 625,260 | [Corrected and original controls](../experiments/OBSERVATIONS.md#cost-and-reproduction) |
| Fact or inquiry | 15 | 718,110 | [Ordered, anonymous, sorted and two auxiliary fits](../experiments/INQUIRY.md#cost-and-reproduction) |
| Operation across turns | 15 | 1,183,815 | [Full and four matched controls](../experiments/TURN-PROGRAMS.md#cost-and-reproduction) |
| Selecting amount pairs | 15 | 1,033,095 | [Five panels with three seeds](../experiments/BINDING.md#cost-and-reproduction) |
| Current numerical request | 9 | 599,058 | [Ordered, sorted and generated labels](../experiments/ASKING.md#cost-and-reproduction) |
| Personal shares | 6 | 654,732 | [Three ordered and three pronoun-masked fits](../experiments/PORTIONS.md#cost-and-reproduction) |
| Question roles | 6 | 685,452 | [Three ordered and three pronoun-masked fits](../experiments/QUERIES.md#cost-and-reproduction) |
| Complete arithmetic plans | 6 | 1,144,716 | [Generated and mixed fits](../experiments/PLANS.md#reproduction) |
| Assignment clauses | 9 | 1,171,602 | [Ordered, masked and repetition panels](../experiments/CLAUSES.md#reproduction) |
| Unseen people | 9 | 1,262,610 | [External common words, case alone and collapsed names](../experiments/PEOPLE.md#reproduction) |
| Deferred relationships | 3 | 405,702 | [Original pointers](adr/0155-remember-rates.md) |
| Deferred relationships with extra contexts | 3 | 405,702 | [Expanded pointers](adr/0155-remember-rates.md) |
| Candidate ownership | 3 | 189,492 | [Shared scorer](adr/0162-learn-assignments.md) |

### First 21 weights

The six choice, nine question-order and six property files are
independent CPU fits. The local rebuild used Python 3.13.12,
Torch 2.13.0+cu130, PyArrow, the pinned GSM8K main training archive
and the local SVAMP exclusion set. Use an absent scratch directory
outside this checkout. Omit `--install` to compare without installing.

```powershell
python -B -m experiments.reproduce_readers ../reader-rebuild --install
python -B experiments/check_reader_assets.py
python -B -m unittest tests.test_reproduce_readers tests.test_reader_assets
```

The one-thread rebuild took 155.749 seconds during other tests.
All 1,290,102 bytes reproduced. The ordered manifest SHA-256 was
`a4b1ef0d7641781c686d80363fb94b5a005f5647a6597fafe2e7736c4487014b`.
The installer checks the entire set, refuses conflicts and creates
absent files exclusively. A disk failure can leave a partial set.
Use a new scratch directory to retry. [Qualification and rollback](../experiments/rust_executor/README.md)
are separate from installing weights. No chat session trains a model.

The [roadmap](ROADMAP-v0.29.md) tracks when a candidate can replace
a reader. The [corrected-request design](DESIGN-corrected-requests.md)
has its own tests for receipt and authority.
