# v0.28.0 — A faster answer to which question?

[Previous release](RELEASE-v0.27.0.md) · [Closed plan](ROADMAP-v0.28.md) ·
[Audit](TRIAGE-v0.28.md) · [Next roadmap](ROADMAP-v0.29.md) ·
[Discoveries](DISCOVERIES.md) · [Essay](blog/the-second-basket.md) ·
[Checkpoints](CHECKPOINTS-v0.28.0.md)

## Changing just the question

**Before.** Chat answered 17 of 1,000 public SVAMP word problems and
none of the other 750 public questions. The first learned arithmetic
programs improved the choice of operation without improving which
two numbers went together.

**Now.** Ordinary chat adds 500 correct answers, all from evaluating
typed expressions. A qualified local Rust build cut the median time
per complete reply from 8.037 to 0.621 ms, preserving every answer
and abstention. Independently written questions still defeat the
new learned readers. Both statements matter for a usable assistant.

**Demonstrate.** Run `python chat.py`. Enter `(12-5)*3` and ask
“Why?” For the harder test, look at [the two baskets](../experiments/word_blind.py).
The same 24 and 57 plums call for 33 or 81. The lexical readers
completed 107, 110 and 106 of 120 new triples from their training
generator. Each completed **zero of 24 independently written pairs**
without constraints.

| One chat, four opened public tasks | SVAMP /1,000 | Objects /250 | Arithmetic /250 | Boolean /250 | Right /1,750 | Wrong | Unscored |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Earlier baseline](adr/0080-public-chat.md) | 17 | 0 | 0 | 0 | 17 | 81 | 1,652 |
| [Default now](adr/0087-expressions-and-transfer.md) | 17 | 0 | 250 | 250 | 517 | 81 | 1,152 |
| [Experimental composition](adr/0091-requested-program.md) | 47 | 171 | 250 | 250 | 718 | 130 | 902 |
| [Qwen2.5 1.5B, shared prompt](../experiments/results/long_reference.json) | 341 | 17 | 0 | 143 | 501 | 801 | 448 |
| Qwen last literal, diagnostic | 427 | 88 | 2 | 143 | 660 | 1,073 | 17 |

The two language tasks alone favor the shared-prompt reference,
358 to 218 against the experimental composition. Asking the same
reference specifically for numerical answers raised its SVAMP
score to **505**, with 427 wrong and 68 unscored. Keep that
different prompt outside the four-task total. Counting a last
literal can credit an intermediate calculation. The opened tasks
are diagnostics. The table does not establish a general benchmark win.

| [Fresh comparison](adr/0091-requested-program.md) | Right /48 | Wrong | Unscored | Both /24 | False numbers /8 controls | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Default | 3 | 3 | 42 | 0 | 0 | 0.618 |
| Experimental | 3 | 4 | 41 | 0 | 0 | 4.051 |
| Qwen, shared prompt | 10 | 18 | 20 | 2 | 1 | 384.641 |
| Qwen, numeric prompt | 28 | 16 | 4 | 9 | 5 | 138.380 |

Times cover all 56 warm single requests, including unscored replies.
The CPU ran one thread. Qwen ran on a laptop GPU. The public GPU
accuracy run was batched separately. A quick refusal is still a
miss on an answerable question. Warm time excludes loading and
qualification. Qwen loaded in 4.161 seconds for the fresh shared
prompt and 3.999 for the fresh numeric prompt. The earlier four-task
run took 5.105 seconds to load. The experimental composition lost one earlier correct
answer. It stays outside plain chat.

## What shipped and what failed

| Closed plan | Before | Now | Demonstrate |
|---|---|---|---|
| §1 Session | Reset reloaded readers | Reuse preserved 11/16 scripts and all 1,750 earlier outputs. Participants gained three scripts and lost three. | [Profile comparison](adr/0083-whole-chat.md), `python experiments/whole_chat.py --measure ../profiles.json` |
| §1 Attribution | Five pairs survived both sentence orders | [Attention and a crop](adr/0074-amount-attention.md) each reached 11/96. [Linked training](adr/0076-linked-claims.md) gained eight elsewhere and corrupted five stored records. | `python experiments/amount_trial.py --check`, `python experiments/linked_trial.py --check` |
| §1 Reports | A name shortcut got the source on all 24 families | Swapping only the verbs defeated it. External categories recovered 20/48 new pairs versus zero without. On another set both readers completed 12/48. | [Direction](adr/0077-report-direction.md), [speaker and listener](adr/0078-speaker-listener.md), [alignment](adr/0079-verb-alignment.md) |
| §3 Language resources | MiniLM put 15/24 first and 22 in five | EmbeddingGemma 2 put 17 first and 21 in five. CPU medians were 10.48 and 106.73 ms. Neither solved both orders of any role pair. | [Retrieval table](adr/0082-embeddinggemma.md) |
| §3 Exact work | Direct Python expressions took 4.75 µs median | Rust took 1.10 µs and matched 6,058 cases. Isolating just arithmetic behind the call boundary in a different program roughly doubled cost. | [Expressions](adr/0087-expressions-and-transfer.md), [operations](adr/0085-rust-operations.md) |
| §3 Quantity readers | Full Python took 8.037 ms per reply, cached Python 2.606 | Rust repeated at 0.622 ms. Dropping padding outright changed 504 votes. The first attempt lost the accelerator on reset. | [All 3,360 votes and retained traces](adr/0089-native-quantity.md) |
| §3 Transfers | With supplied roles the ledger solved 18/18 pairs | Routed proposals solved 4/18 versus one for Qwen. A simpler unit check with supplied roles won 12/12 on a separate test. | [Transfers](adr/0087-expressions-and-transfer.md), [requested units](adr/0090-requested-units.md) |
| §3 Categories | No object-counting answers correct | The candidate solved 171 of 250, with two mistakes and 77 unscored. Summing everything got 204 right and 46 wrong. The candidate completed zero fresh pairs. Another route answered a negated list. | [Counting study](adr/0088-counted-classes.md) |
| §3 Last calculation | Four usable one-step training questions | With synthetic examples the best raw lexical SVAMP score was 147. Requiring legal counts raised it to 276. A masked control reached 278. | `python experiments/requested_trial.py --check`, `python experiments/requested_controls.py --check` |
| §3 Proof | A proposed formal correspondence | AnTT checked seven named statements, with an empty-cache median of 83.5 ms after a roughly ten-minute build. Rattle was not built. | [Separate kernel and corruption checks](adr/0084-antt-check.md) |
| §5 Cost | Three WRITE tests took 503.604 seconds | Parser reuse took 96.848 seconds and missed an in-place rule change. Suppressing restore writes changed failure behavior. No gate change. | [Batch trial](WRITE-BATCH.md), [restore probe](RESTORE-PROBE.md) |

## Decisions and discoveries

Two probes explain why the team kept looking. A [speaker handoff](adr/0075-speaker-handoff.md)
raised 11 to 17 of 96 on previously seen cases but invented a
speaker named Evidence. [Anonymous word links](adr/0086-exchange-links.md)
went from zero to three of 12 exchange pairs. Changing demonstration
directions tied or beat that result in 24 of 64 alternatives.

Retire the completed measured-bottleneck entry from the backlog.
Keep the [failed reset replay](../experiments/results/quantity_reset_loss.json),
cached Python and the unseeded negative control. The next runtime
change owes state and whole-chat comparisons of its own. A Rust
library is optional and never downloaded by chat.

Three findings in [discoveries](DISCOVERIES.md) explain why the
numbers need their context. A zero suffix changes a recurrent state.
Hiding the words of a question can leave its length visible. Getting
both people right can still attach the amount to a window.

At the freeze, §2's [assumption test](DESIGN-what-follows.md) and
§4's [corrected requests](DESIGN-corrected-requests.md) still awaited
independent construction. They move separately to §§1 and 4 of the
[next plan](ROADMAP-v0.29.md). Earlier timer results cannot establish
which request completed. §1's remaining attribution and correction
work is a prerequisite for §2 there. The [new clarification design](DESIGN-whose-box.md)
requires both continuations of an earned question. §3's passage and
transfer claims need verified roles first. §5 keeps the full release
gate. See [triage](TRIAGE-v0.28.md) for the two prior releases,
parked work, and the limits on general conversation and human use.

## Checkpoints

The [installation and replay guide](CHECKPOINTS-v0.28.0.md) maps
all **57 fits** to exact files, dependencies, training commands,
per-arm tests, notices and ZIP hashes. Each learned arm preserves
seeds 11, 23 and 47. The uncompressed models total 7,764,810 bytes.
All four archives together are 6,921,136 bytes.

| Archive | Fits | Question | First replay |
|---|---:|---|---|
| `corollary-v0.28.0-amounts.zip` | 12 | Can an amount lead back to the right object, owner and claim? | `python experiments/amount_trial.py --check` |
| `corollary-v0.28.0-participants.zip` | 12 | Does a dictionary or learned verb location repair reversed roles? | `python experiments/participant_trial.py --check` |
| `corollary-v0.28.0-programs.zip` | 15 | Does the first or last calculation answer the question? | `python experiments/requested_trial.py --check` |
| `corollary-v0.28.0-inventory.zip` | 18 | Can the reader count classes, identify an exchange and reject a changed unit? | `python experiments/transfer_role_trial.py --check` |

Use the [v0.27.0 archives](CHECKPOINTS-v0.27.0.md) for the earlier
readers, including quantity inference, and [v0.26.0](CHECKPOINTS-v0.26.0.md)
for the nine original files. These remain on their own releases.
The 24 local vocabulary-dependent fits still require authorized
samples and local reconstruction. No new fit is seed-only. No raw
corpus, qualified DLL, external embedding model or GPU reference
is distributed here.

## Reproduce

From a clean checkout use the [Python 3.13 setup](CHECKPOINTS-v0.28.0.md#prepare-only-what-you-need).
Only the first command and manifest-independent tests below can run
without the corresponding assets. Install the four archives before
checking the manifest, and follow the linked instructions for data,
model and native dependencies before the larger replays.

```powershell
python chat.py
python experiments/check_next_assets.py
python -m unittest tests.test_whole_chat tests.test_requested_score
cargo test --manifest-path experiments/rust_executor/Cargo.toml --locked --offline
python -m unittest discover -s tests -v
```

## Full verification

The [first discovery](../reports/test_gate_v028/initial.md) at
`552ce73` exposed a test isolation error.
Restoring the entire environment in the noun fixture removed
an empty Git setting on Windows. This broke later history checks.
The [fix](../tests/test_noun_facts.py) scopes the mock to the
corpus module. No product code or model changed. The new fixture
and the quotation audit passed together in the 23-test preflight.
[Full discovery](../reports/test_gate_v028/runs.md) at `af95758`
completed 4,362 distinct tests in 11,777.600 seconds. **4,357
passed, five skipped**, zero failures and zero errors. The
[module results](../reports/test_gate_v028/outcomes.tsv) cover
270 modules. No earlier result was substituted. Only documentation
and review or verification evidence changed after that revision.

## Ledger verification

All seven commands passed at `af95758`. The isolated worktree stayed
clean. Their 417.031 seconds overlapped discovery. A separate
427.172-second pass at `552ce73` preceded the test isolation fix.

| Command under `scripts/` | Seconds | Result |
|---|---:|---|
| `check_regeneration.py` | 7.455 | 25 seeds reproduced their outputs |
| `check_report_regeneration.py` | 202.203 | Three clean reports and the declared historical decomposition snapshot |
| `validate_nodes.py` | 4.136 | 12,777 statements across 27 corpora |
| `match_signatures.py --write-report reports/signature_matches.json` | 55.877 | 975 typed twin groups, zero ladder violations |
| `specialize.py --write-report reports/specializations.json` | 88.634 | 713 edges including 624 across disciplines |
| `measure_compression.py --write-report reports/compression.json` | 56.946 | Zero parse problems skipped |
| `ingest_wold.py reach` | 1.780 | Pinned WordNet, 1,395 of 1,460 mapped across sources |
