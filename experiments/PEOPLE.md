# Who received the share?

[ADR 0149](../docs/adr/0149-unseen-people.md) tested whether
a small network can allocate quantities to people it has never
encountered. It improved restraint. It did **not** solve the
personal questions.

## What reached the model

“Ivex paid 3 and Zex took 4. Ivex agrees.” and the same sentence
ending in “Zex agrees.” had identical inputs under the previous
vocabulary. The [new view](people_fit.py) assigns up to four
turn-local slots by first mention. Both occurrences of Ivex
get one ID. The reader scores 11 actions and eight roles per
literal. A majority must agree on the complete decision.
[Chat](people_chat.py) resolves slots back to case-folded
spellings in the current problem. It rejects unbound pointers,
duplicate writes and sums exceeding the whole before changing
any shares. Each share retains its message and literal position.
Changing problems or resetting clears the ledger. A change of
slot number alone cannot change ownership.

This uses multi-letter title case and a lookup of non-proper
forms seen at least twice in the pinned English Web Treebank
training split. It is a candidate generator. It can miss names
that are ordinary words, lowercase text and aliases, or confuse
places with people. Further candidates beyond four lack an
address. No list of test names, phrase matching, retrieval of
answers or Ollama calls enters the decision.

The [new lessons](people_lessons.py) add 8,593 examples to the
16,692 earlier ones. They include 1,196 groups in which grammar
changes the recipient at fixed name and number order. All three
conditions share a 435-entry vocabulary and three matched
initializations. Each [fit](results/people_fit.json) has
32,187 parameters. Each seed trains for 12 epochs. The minimum
label errors forced by indistinguishable inputs were 1,630
when all names had one token, 112 using capitalization alone
and 10 with the common-word filter. Earlier lessons treating
an unfamiliar person's question as unclear can contradict
the new address labels. The collapsed condition still has
a spelling table outside the network. A separate inference
control merges the memory addresses themselves.

## Independent comparison

An independent writer created [72 histories](people_blind.json)
with six unscreened rates, two reversals per rate and six final
questions per prefix. The literal values and the order of first
mentions stay fixed within each pair. The 24 evaluated spellings
occur in neither the training roster nor the model vocabulary.
There are only 12 distinct tests of allocation. All 12 openings
succeeded for the primary reader. Each assignment contains an
unknown word and none repeats a training encoding. Four of 24
personal question encodings occur in training.

The [input audit](../tests/test_people_study.py) found a remaining
collision in rows 31 and 59. Swapping “directed” and “designed”
changes who gets the screens. Both verbs are unknown, so all
three arms receive identical IDs across that pair. Even the
collapsed control can distinguish the other five pairs by
other words. This set alone cannot establish whether distinct
name tokens are necessary for reversal.

The [scorer](people_score.py) checks the independent [keys](people_keys.json),
pairs, exact calculations and capture digests. Every method
received the same three user messages and its own replies.
We sealed predictions before using the keys. A separate reviewer
saw only 98 distinct final replies in digest order. The
[review](people_review.json) counts a numerical commitment in
prose, including a wrong one. A reply without a number can
still be unhelpful. Greedy Qwen2.5-1.5B-Instruct ran locally
with the same two prompts as the [previous trial](CLAUSES.md).

| Final answer | Right / wrong / unanswered of 48 | Personal right of 24 | Extra numbers on 24 unknowns |
|---|---|---|---|
| Ordinary chat | 0 / 0 / 48 | 0 | 0 |
| Previous reader | 11 / 18 / 19 | 0 | 16 |
| New reader | 12 / 2 / 34 | 0 | 0 |
| Capitalization alone | 12 / 0 / 36 | 0 | 0 |
| Collapsed name tokens | 12 / 8 / 28 | 0 | 8 |
| Merged memory | 12 / 2 / 34 | 0 | 0 |
| Qwen numeric | 9 / 39 / 0 | 3 | 20 |
| Qwen shared, strict | 2 / 18 / 28 | 0 | 8 |
| Qwen shared, reviewed | 3 / 42 / 3 | 1 | 21 |

Only the shared prompt changed under review. See the [full
results](results/people_score.json) for all seeds and the
earlier arithmetic base. The primary reader attempted 14 of
48 answerable questions. All 12 correct replies were about
the whole. Both mistakes were corrections. No personal
answer had exact evidence. No seed completed a full reversal.
The raw count exceeds both references on this small set for
a reason unrelated to learning who owns an amount.

## Which part failed?

In one pair Tavrin delivered five drones to Melvi and kept
eleven. The system stored five for Melvi and eleven for the
witness. When Tavrin instead took delivery from Melvi, both
assignments were correct. Even then the reader missed the
two personal questions. Getting a name token right gives
no assurance that the corresponding event was understood.

The [opened audit](results/people_audit.json) got both shares
right once in 12 prefixes, tying collapsed tokens. The primary
reader committed three splits, two with a wrong owner. It
recognized 16 of 24 personal requests. Even given the roster,
pairing by first mention got two splits, nearest mention one,
and nearest preceding mention two. None completed a reversal.
Simple name equality against **supplied** shares separated all
24 owners from all 24 others on these named requests. This
control already knows the question type and has perfect memory.

In a [separate intervention](results/people_intervention.json)
we held the opening and assignment replies fixed and changed
only what was available at the last named request.

| Supplied information | Correct of 24 | Wrong | Unanswered | Extra of 24 |
|---|---|---|---|---|
| Nothing | 0 | 0 | 24 | 0 |
| Requested person | 4 | 0 | 20 | 2 |
| Both sourced shares | 16 | 0 | 8 | 0 |
| Person and shares | 24 | 0 | 0 | 0 |
| Person and swapped shares | 0 | 24 | 0 | 0 |

Improving the question reader alone can expose a bad write.
Score candidate participants against the action and literal
together, and test actor, recipient, reporter and quotation
roles separately. Require a win over simple positional controls
and count incorrect writes even when the final turn abstains.

## Retention and cost

The [retention replay](results/people_retention.json) preserved
all previous public replies. The four tasks give 828 correct,
384 wrong and 538 unanswered of 1,750. This includes 500 exact
formal answers, 155/1,000 SVAMP and 173/250 object counts.
On the two language tasks that is 328/1,250 versus the
[earlier shared Qwen](../docs/adr/0124-item-histories.md#retention-and-resources)
at 358. Of 1,312 prior prefixes, one public hit became unscored,
two errors became unscored and two quiet turns gained unsolicited
numbers. Twelve of 16 scripts finished. Prior assignment hits
fell from 19 to 16 while extra answers fell from ten to zero.
The earlier plan set gained two hits and the original portion
set gained three. The existing cookie regression still passes
in the experimental session. Plain chat remains unchanged.

The [Rust comparison](results/people_bench.json) replaces both
opening and follow-up networks on a single CPU thread. Tokens,
the vote, memory and explanation stay in Python. It checked
1,370 opening calls with 113,898 logits and 595 follow-up calls.
The largest absolute differences were 0.00001526 and 0.00001145.
One opening needed a full Torch retry, with no native failures
or changes to replies, paths or stored evidence. Packing and
qualification took 853 ms and 896,952 extra packed bytes.

Across six alternating warm rounds, median wall time including
reset and capture fell from 257.03 to 104.39 ms for 72 histories
(59.4%). Median time inside three replies fell from 2.81 to
0.74 ms and p95 from 3.50 to 1.46 ms. The two GPU references
took median 428 and 2,137 ms respectively, with 4.18 s setup
and 3,134,515,712 peak allocated GPU bytes. The systems generate
different amounts of text and abstain at different rates.

## Reproduction

Use the [previous setup](CLAUSES.md#reproduction), the pinned
EWT training archive and a newly qualified local Rust build.
The nine independent CPU weights total 1,262,610 bytes.
The first training process took 262.56 seconds, the independent
byte-identical rebuild 259.80 seconds and both reference prompts
275.11 seconds. Captures took 22.70 and 18.92 seconds. Verification
and timing took 23.91 seconds, scoring 2.21 seconds and the
two diagnostics 5.75 and 4.86 seconds. Some processes overlapped.
These are research costs separate from the release suite.

```powershell
$out = "../people-captures"
New-Item -ItemType Directory $out
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
python -B experiments/people_fit.py experiments/results/people-fits > "$out/people_fit.json"
& $gpu -B -m experiments.people_reference experiments > "$out/people_reference.json"
python -B experiments/people_capture.py > "$out/people_dialog.json"
python -B experiments/people_capture.py --retention > "$out/people_retention.json"
python -B experiments/plan_bench.py $out --people
python -B experiments/people_score.py $out
python -B experiments/people_audit.py
python -B experiments/people_intervention.py $out
python -B -m unittest tests.test_people_identity tests.test_people_native tests.test_people_study
```

Use an absent weights folder. If installed, train elsewhere
and compare all nine hashes. Keep the original fit receipt
because elapsed times vary. A different sealed digest requires
a new independent review.
