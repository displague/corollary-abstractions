# v0.28 triage — What did the person ask for?

**Scope** covers `v0.27.0..af95758` and the [current plan](ROADMAP-v0.28.md).
Plain chat gained a calculator and a faster way to reuse its readers.
On 1,750 public questions the calculator accounts for all 500 additional
correct answers. The default still gets 17 of 1,000 word problems right.
Two promised experiments never reached construction. Both remain open
with separate requirements below.

## 1. What someone can try

| Surface | Decision at the freeze |
|---|---|
| [`python chat.py`](../chat.py) | Offline. Try `(12-5)*3` and “Why?” or `True and not (False or False)`. The bounded [expression evaluator](adr/0087-expressions-and-transfer.md) answered both sets of 250 formal questions. Plain chat scored 517 right, 81 wrong and 1,152 unscored overall. |
| [Trips and recipes](CHAT-RESULTS.md) | A reported 20 miles per day and three days give a conditional 60 miles. With the [prior weights](CHECKPOINTS-v0.27.0.md), `--facts examples/rates.json` supports 16 eggs for 64 cookies and 24 cookies from six eggs. An imagined share, a return to actual supplies after a detour and a request for missing baking time still need a joint test. |
| [Experimental options](DESIGN-context-and-successors.md) | `--concepts` covers taught terms and conditions. `--lessons` adds reporting words. `--participants --compare` can show candidate WordNet categories for a recognized report with the local dependencies installed. An offered meaning can be wrong. `--local` uses an optional generator whose replies remain unverified. Free conversation and human usability remain open. |
| [Formal prompt](../scripts/harness.py) and [HTTP profiles](../scripts/serve_chat.py) | Separate from root chat. The prompt can render a supposition. The formal profiles retain their prior contracts. Neither surface gained the symbol ledger, declaration repair or the experimental readers. |

[Reader reuse](adr/0083-whole-chat.md) preserved 11/16 complete scripts
and every prior public reply. The reset, recalculation and explanation
sequence fell from about 33 to 10 ms. Retain the fresh-process rollback.
Participants gained three report scripts and lost three scaling scripts.
Changing priority lost both directions of a report involving speed.
The selection applies to plain chat with the original weights. A new
reader still owes its own replacement test and blinded chat comparison.

[Qualified Rust quantity inference](adr/0089-native-quantity.md)
preserved the later 1,750 replies, errors included. Warm medians were
8.037 ms for Python, 2.606 for Python with cached padding states and
0.621 for Rust. The repeat gave 0.622 for Rust. The failed first run
dropped the native engine on reset. Removing padding without preserving
its state also changed decisions. Keep Python fallback, near-tie checks
and the previous checkpoints. Only two labelled edits changed a stored
problem in 120 routed turns. Trace missing setup, reference and correction
separately before claiming better edits. These timings exclude startup.

## 2. Drift across the two earlier releases

**[v0.26 plan](ROADMAP-v0.26.md) and [release](RELEASE-v0.26.0.md).**
The [scaling session](NATURAL-QUESTIONS.md) still offers side-by-side
readings. Rules scored 15/32 and the three learned fits 13, 13 and 12.
Agreement preserved every learned error. Keeping the revised mass when
“only” the volume changes and resolving A29/A30 are regression checks.
Seven [scanner misses](VISIBILITY-AUDIT.md) remain. For a claim about
ordinary corrections, recruit independent speakers, hold out wording
families and give both arms the same retry budget. Count accepted wrong
offers, next-turn recovery and abandonment. Human usability remains unmeasured.
The [essay's late receipt](blog/when-two-readers-agree.md) still awaits §4.

**[v0.27 plan](ROADMAP-v0.27.md) and [release](RELEASE-v0.27.0.md).**
One entry point survived. The goal of returning to a reported belief,
a hypothetical and an actual fact without confusing them remains partial.
Changing sentence order previously changed 35/96 results and overwrote
two known limits. Preserve both orders, empty and preloaded records,
the twelve old rule fixes and the [103 retained lesson completions](DESIGN-stance-transfer.md)
that coincided with zero new direct pairs under isolated updates.
The [essay's two boxes](blog/the-cat-on-the-sofa.md) still await §4.

## 3. Partial results and named dependencies

These are dependencies for claims still owed under §§1 and 3 of the
current plan. **Any future direction or scheduling is subject to the
isolated design review.** The [backlog](BACKLOG.md) retains the cases.

* **Answer who said what.** [Attention](adr/0074-amount-attention.md)
  and a sentence crop each completed 11/96 pairs in both orders.
  Neither solved a named report pair in both. [Linked training](adr/0076-linked-claims.md)
  gained eight pairs but lost 20 direct replies and corrupted five
  records. The closed reader completed all 48 old reversals and
  zero on fresh A/B. The external reader finished 46 old pairs,
  [20/48 on A/B](adr/0078-speaker-listener.md) and [12/48 on C/D](adr/0079-verb-alignment.md).
  On that last set 26/48 had both people right under separate voting.
  All 14 remaining losses involved the object. Before answering what Jo
  believed versus what the user knows, vary the competing noun, owner,
  bystander and source independently. Retain the window mistaken for
  the object, Evidence mistaken for a speaker and AZ10's denial.
* **Answer the requested quantity.** [Signed exchanges](adr/0087-expressions-and-transfer.md)
  reached 18/18 with supplied roles and 4/18 in chat. One provisional
  event used “individual” as the unit. With supplied frames the [plural
  mention control](adr/0090-requested-units.md) solved 12/12 contrasts
  versus two for learned regular matching. Keep the implicit follow-ups
  it loses. Hold people and items fixed while changing the question
  between receipts, payments, net and stock. Require a missing opening
  balance to block a stock answer. Retain the [negated list](adr/0088-counted-classes.md)
  where another route offered 18 oranges after a specialist declined.
* **Test generalization before replacement.** [Terminal supervision](adr/0091-requested-program.md)
  yielded four single-operation training examples. With 3,600 synthetic
  questions the lexical fits completed 107, 110 and 106 of 120 new
  triples from the same generator, then zero of 24 independently written
  pairs each. Nonnegative reranking answered all eight unsupported
  controls per fit. The routed trial gained 31 SVAMP successes, lost
  one and gave 128 wrong answers. Keep it experimental. For composition,
  audit source families, then compare operation and addresses on the
  386 training and 101 held chains. Only 25 contain distractors.
  Preserve all 16 scripts and 1,750 public outcomes as regression evidence.
* **Use a source to justify an answer.** [MiniLM](adr/0081-dictionary-search.md)
  found 22/24 targets in five. [EmbeddingGemma 2](adr/0082-embeddinggemma.md)
  improved first place from 15 to 17 and lost one top-five hit. Both
  failed every role pair. A passage-based answer needs a selected
  revision, cited span, checked roles and a missing-detail control.
  Contrast two recipes with identical units. Plain notes remain open.
  Park live web access and a vector service pending source checks and a
  measured need for external indexing.
* **Claim transfer across representations.** The [six-seed pilot](TRANSFER-RESULTS.md)
  reduced the sensor budget from 128 labels to zero at 80% accuracy.
  Text still needed 32 and the supplied-reliability rule expects 86.7355%
  with zero. Keep independent models. A shared core needs matched recipe,
  ratio and simulated inventory episodes, unfamiliar layouts, broken
  pairings, a frozen random control and retention in both directions.
  [AnTT](adr/0084-antt-check.md) checked a typed mapping and a supplied
  one-slot policy. Linking source IDs to statements and checking the
  classification remain prerequisites for any claim about chat.
  Park compiler migration. The small proof check gives no runtime
  comparison for Rattle.

## 4. Two unstarted commitments

| Current plan | Construction prerequisite | What still depends on it |
|---|---|---|
| §2 [Consequences under an assumption](DESIGN-what-follows.md) | Freeze two objects, four assignments, both queries and both views. Obtain independent truth tables. Separate the always-open, last-mention and all-speakers-as-user controls. | Only then compare evaluator and independent checker on every record, witness and corruption. Require unchanged memory. Zero supported readings leave language untested. |
| §4 [Corrected requests](DESIGN-corrected-requests.md) | Freeze independent histories, per-cutoff labels, effect-time and parent-ID contrasts, ties and literal corruptions. Publish ceilings and results for acceptance time, arrival time, hidden identity and always-incomplete controls. A perfect control voids its contrast. | Only then test the reporter and separate verifier on visible prefixes. Require every stage, application-time status and current completion to agree and every planted change to be caught. The [timer pilot](DELAYED-CORRECTIONS.md) and conversational edits supply neither gate. |

## 5. Deliberate deferrals

Keep the [earlier decisions](TRIAGE-v0.27.md) and [reopening tests](TRIAGE-v0.26.md).
No new chat route reaches durable library writes. This is the sixth rotation
from v0.23 honoring STRANGER-GATE. Run it before opening one.
HANDBACK's sixth decision still requires at least 15 restricted guest
cases and evidence for asking. Declaration repair awaits the frozen
algebra, independent draw, reproducible decoding and executable
containment tests. Session names leave the naming review negative.

Keep the live B7 failure pending a live Plan run or separately tested
wire amendment. GUEST AXIOM needs an external correction log and drawing
rule. ECHO needs independent adjudication or a narrower claim. VERDICT,
DEBT NOTES, COURIER and WORD OF HONOR have no dependent here. A local
clarification supplies no partition witness for EARNED ASK. Park
word-versus-fact repair until ambiguous targets can be refused, and
unnamed-object tracking until two hidden histories can share observations.

The energy and monetary cost ledger takes its twelfth deferral from
v0.17. TOLL still lacks a denominator or calibration. The changed
throughput scorer prevents direct comparison with v0.17. DIMENSION
still needs an evaluation exposing scale and rounding errors.

## 6. Verification cost and moving pins

[Launch through verified downloads](RELEASE-SHADOW.md) took 6 h 13 min
37 s at v0.26 and 3 h 11 min 25 s at v0.27. Both suites had five skips.
The **5–15 minute** target covers that entire interval. [Parser reuse](WRITE-BATCH.md)
cut three cases from 503.604 to 96.848 seconds and matched all 103
WRITE outcomes in a separate 810.147-second run. Changing a rule
in place returned a stale alias. The settings-aware worker has only
small controls. [Selective restore](RESTORE-PROBE.md) changed read-only
failure behavior. Keep both isolated. Before changing the gate, compare
same-revision discovery, receipts, rollback, invalidation and ordering
across isolated workers. Record queue, checks, review and publication.

All forty test modules added since the previous tag are retained.
Existing test modules at that tag did not change. The corpora,
holdouts, formal scripts, protocol, reports and
throughput task book stayed fixed. No guard was repeatedly weakened
and reset.

| Change | Decision |
|---|---|
| [Noun fixture](../tests/test_noun_facts.py) | Full discovery at `552ce73` exposed a Windows process environment leak. Running the new noun test before the historical quotation audit reproduced a Git child failure. Isolate the mock at the corpus module in `af95758`, keep all assertions, check both in order and repeat the full gate. |
| [CB12](adr/0076-linked-claims.md) | The scanner reserved “positive”. Count the unreadable statement as a miss in this study. Earlier validation stays strict. |
| [GPU prompt](adr/0091-requested-program.md) | Retain the 14 wrong Boolean answers on the 48 arithmetic turns. Report the later numeric-only 505/1,000 SVAMP result separately from 341 under the common prompt. |
| [Asset manifest](../experiments/check_next_assets.py) | The 48 candidates at `e961024` gained nine requested-program fits at `552ce73`. Preserve all 57 paths and hashes across ten directories, 7,764,810 bytes. Retain the [nine earlier files](CHECKPOINTS-v0.26.0.md) and [v0.27 archives](CHECKPOINTS-v0.27.0.md) as dependencies. Keep local approvals and restricted samples out. |

This audit makes no v0.28 gate claim. The seven ledger verdicts
including pinned WordNet, full frozen suite, independent design review
and fresh download verification each require their own evidence.
