# When a share changes the recipe

At three eggs per dozen, 64 cookies need 16 eggs and a share of
12 needs three. Ordinary offline Chat gets the first answer.
It sometimes treats a share as a change to the recipe itself.

## What was already known

The [eight-turn example](owner_replay/observer_retention.py) was
already open. The unit tests (in v0.30.0, `tests/test_quantity_chat.py`)
provide mocked readings for the local conversation path. This
[diagnostic](portion_loss.py) sends user turns to ordinary Chat
with no injected reader, fitted changes, local model or network.

Before the manual replay at `61b0a9e`, we expected the exact
calculator to handle both amounts, Chat to answer at least one
direct recipe and at least one role swap or correction to fail.
All three expectations held. After seeing one destructive swap,
we predicted more recipe changes when an allocation repeated a
recipe amount. This held on the 32 matched histories below.
We wrote the repeatable diagnostic after opening those results.
These are regression probes on one recipe and closely related
wordings. They provide no independent accuracy estimate.

## What survives

The recipe survives all five intervening social turns. Before
“Assume you want 12 cookies”, the four-turn recent history has
already dropped the opening question. The dedicated problem
still contains the three quantities and their units. Supplying
12 directly to [Problem.compute](quantity_literals.py) gives
three eggs. Only the evaluator performs that check.

On a separate replay of the assignment against that stored
problem, all three [quantity readers](quantity_reader.py)
proposed editing the denominator. All three [link readers](quantity_links.py)
returned pass. Chat can stop at the first disagreement. It asked
which number to replace, stored no share and answered the last
question exactly as it did in an empty session.

The available actions are new, edit and pass. The
[portion path](quantity_chat.py) requires local assistance
and holds a single assistant share. No offline action here
identifies a hypothetical owner or queries that owner's share.

## Role swaps and corrections

Each matched history opens with the same recipe, allocates two
amounts to the user and assistant, then asks about the assistant's
eggs. Cross 12 or 4 cookies with 8, 16, 20 or 24. Reverse the
amount order and independently swap I and you. Always choosing
the first amount or always choosing the last gives the correct
share on 16/32 each. Neither shortcut solves a pair of role swaps.

| First person named | One amount | Histories | Recipe changed | Share stored | Target mentioned |
|---|---|---:|---:|---:|---:|
| Assistant | 12 | 8 | 0 | 0 | 0 |
| User | 12 | 8 | 8 | 0 | 0 |
| Assistant | 4 | 8 | 0 | 0 | 0 |
| User | 4 | 8 | 0 | 0 | 0 |

“I get 8 cookies and you get 12 cookies” changed the denominator
to 8. Chat answered 24 eggs for the batch. Reversing just the
pronouns left the recipe intact. In all eight damaged histories
the allocation elicited a number. All 32 final replies contained
no digits and matched the empty-session reply.

Eight additional histories assign 8 or 12 cookies to one person,
with or without revising that portion to 24. Both revisions from
12 changed the recipe to three eggs per 24 cookies. All eight
follow-ups matched their respective empty-session replies. In
contrast, all three explicit recipe corrections changed the intended
slot and mentioned the expected result. Changing the batch to 24
gave six eggs, doubling the egg count gave 32, and replacing a
dozen with eight gave 24.

The [report](results/portion_loss.json) counts a change at any
turn after the opening, even if later undone. It compares the
entire problem and unit names, separately recording changes to
the denominator. A target mention requires an exact integer and
unit in the final reply. It cannot establish correct reasoning.
Counting digits cannot detect a number written in words.

Next separate the participant, hypothetical scope and amount
of a share from the recipe slots. Test false edits alongside
genuine corrections and held-out owners, wording and domains.
Require the original batch to remain available after a share
changes. Keep concealed examples for a new writer.

## Reproduction

Use the three mixed quantity checkpoints and the three link
checkpoints for seeds 11, 23 and 47 under `results/quantity-identity`.
The default reuse profile ran 47 reset sessions and 141 user turns
including three empty-session controls. Two Python processes
produced identical reports in 2.24 and 2.09 seconds including
startup on this machine. This measures diagnostic cost only.
The report hashes the input schedule, replies and state snapshots,
all six checkpoint files and the independent votes. It omits
raw turns, timings and machine-specific paths.

Report SHA-256 after normalizing line endings to LF is
`1806932343b6dbdc6e2df5fdfd879fbc257f62a9fdbdfac8fae272b1f9404e6a`.

```powershell
python -B experiments/portion_loss.py
$env:COROLLARY_SLOW_TESTS = "1"
python -B -m unittest discover -s tests -p "test_portion_loss.py"
```
