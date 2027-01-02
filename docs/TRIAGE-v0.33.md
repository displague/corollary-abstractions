# v0.33 triage: does that answer it?

[Plan](ROADMAP-v0.33.md) · [Release](RELEASE-v0.33.0.md) ·
[Next plan](ROADMAP-v0.34.md) · [Backlog](BACKLOG.md)

**Scope:** `v0.32.0` to the v0.33.0 tag, v0.32.1 included.

| Item | Outcome | Where it goes |
|---|---|---|
| §1.1 The answer-checking reader | **Missed alone, shipped with the rules beside it** | [Release](RELEASE-v0.33.0.md) |
| §1.2 Stories that do not settle their question | **Not started** | [v0.34 §3](ROADMAP-v0.34.md) |
| §1.3 Composed replies | **A design for the smallest case** | v0.34 §1 |
| §1.4 Live search | **Not started**, asked for by the owner | v0.34 §4 |
| §1.5 Missing laws | **Not started.** New evidence: most failed follow-ups want one | v0.34 §2 |
| §2 Take that back | **Not started** | [Backlog](BACKLOG.md), as §2 itself said |
| §3 Read more of what new people write | **Not started** | v0.34 §5 |
| §3b What earlier releases could do | **The six small ones shipped** | The rest: v0.34 §5 |
| §4 Remove outgrown Python | **Not started.** The scaling follow-ups (§4.2) are now in Rust, so that file can go next | v0.34 §6 |
| §5 Standing checks | **Done** | v0.34 §7 |

## Drift since v0.31

- **"Take that back" is parked.** It was the title of v0.31's plan and of v0.32's, and second in
  v0.33. The cookie conversation, promised since v0.28, is parked with it. Nothing in v0.34 needs
  either. The design stands and is not refuted.
- **The rule "what misses is not installed" held.** The readers missed by one answer and stayed out
  until a second test with its own bars.
- **That second test had other bars than the first**, which were registered beforehand: six better on
  "right less beside the point", where the first asked for half the useless quotations. By the
  first bar this release would have missed again. [0256](adr/0256-both-searches.md) says what was changed.
- **People have still not been tested.** Writers and judges are models.
- **Releases in 5 to 15 minutes:** missed again. The full check takes about 12 minutes and the gate
  and tests 7 more.

## Guards

No pin was weakened. One test chat asked "how fast is light", which is now refused. It asks another
question, and the loss is in the notes.
