# Which parts answer a message?

Start with `python chat.py`. You can follow a calculation with
“Why?” or clear conversation state with `reset`. Open conversation
through `--local` is optional. All Corollary results on this page
use the offline path. A separately prompted local Qwen model serves
as a reference only.

| Path | What runs | What the measurements allow us to say |
|---|---|---|
| Plain chat | Conversation state, exact expressions, rates and the installed word-problem readers | [517/1,750 public answers](RELEASE-v0.28.0.md), of which 500 are formal expressions. |
| Plain chat with qualified Rust | The same features and decisions with optional native expression and quantity execution | [All 1,750 outputs and 16 scripts matched](adr/0089-native-quantity.md), including known failures. Median warm reply about 0.62 ms. |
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

## Reproduce the first 21 post-freeze weights

These are separate from the [57 v0.28 checkpoints](CHECKPOINTS-v0.28.0.md).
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
