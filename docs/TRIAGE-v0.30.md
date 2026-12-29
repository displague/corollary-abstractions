# v0.30 triage: did the experiments reach the conversation?

[Plan](ROADMAP-v0.30.md) · [Release](RELEASE-v0.30.0.md) ·
[Next plan](ROADMAP-v0.31.md) · [Backlog](BACKLOG.md)

**Scope:** `v0.29.0` to the v0.30.0 tag.

The plan asked whether a lesson changed an answer. That was not built. The
cycle turned to a more basic gap: hundreds of experiments had taught us
things that nobody talking to the assistant could use.

## Each planned item

| Item | Outcome | Where it goes |
|---|---|---|
| Shared Rust decision layer | **Shipped.** One session serves chat and both APIs. | [Release](RELEASE-v0.30.0.md) |
| §1 Follow a word to the right owner | **Partial.** Owners and reported claims are kept apart. The "either box" question is not answered. | [v0.31 §4](ROADMAP-v0.31.md) |
| §2 Test a lesson inside a conversation | **Not started** in the live session. Lesson histories were built and scored offline. | [v0.31 §3](ROADMAP-v0.31.md), after facts can be replaced |
| §3 Outside knowledge and transfer | **Partial.** Two public sources now decide words live: a treebank and a dictionary. No passage lookup. | Passage lookup parked. Nothing in v0.31 needs it. |
| §4 Corrected requests | **Not started**, for the third release. | Parked. Nothing in v0.31 needs it. |
| §5 Faster verification | **Partial.** The full suite now runs in parallel. | [Release](RELEASE-v0.30.0.md#checks) |

## Drift since v0.28

- **Experiments kept growing and chat did not.** v0.28 and v0.29 each
  published research readers and kept the ordinary chat reader. An
  [audit](adr/0221-experiment-audit.md) then found 586 experiment files,
  four of them replaced by the live session. The new rule in
  [AGENTS.md](../AGENTS.md) is the answer: a finding counts once the live
  session runs it and a gate protects it.
- **A stale number was used as a target.** [ADR 0225](adr/0225-scaling-laws-in-the-session.md)
  was registered against 38 right and 17 wrong. The Python reader in chat
  today gets 81 right and none wrong on the same questions. Measure the
  running program, not its old results file.
- **The cookie conversation** (an imagined share, real supplies, a missing
  baking time) was promised in v0.28 and v0.29. It is still not
  demonstrated. It is a named test in [v0.31 §4](ROADMAP-v0.31.md).
- **People have not been tested.** Every "new author" is a separate model
  that has not seen this project. That was true in v0.29 too.
- **The 5 to 15 minute release target** is still missed.

## Guards

No existing pin was weakened. The registry census was sealed again because
line numbers moved. Its list of kinds did not change.
