# 0229. Counting a category, in the Rust session

Status: tried twice and not installed, 2026-12-29. The code is on the branch
`feature/counting`.

## Why

v0.29's research setup answered 173 of 250 public counting questions, with
16 wrong. Ordinary chat and both APIs answer none, then and now.

## The first plan, dropped

The plan was to connect that setup's three small networks, which already
run in Rust. Two of three agreeing gets 183 right and 2 wrong on the public
questions. But a new author's 40 conversations (`experiments/counting_a.json`)
get **no answer at all**, and neither do our own 28 older sentences. The
public questions all say "I have a flute, a piano, ... How many musical
instruments do I have?" The networks learned that pattern. Connecting them
would raise a score and help nobody.

The shared session today gets 3 of that author's numbers right, none wrong.

## The plan now

`counting.rs` keeps one list per chat: amounts and the things they count,
in any message. A question names a kind. Open English WordNet decides which
things belong. The answer names what was counted and what was left out.
Things lost, given away, bought or corrected change the list. A change it
cannot place, or a vague amount of the kind asked about, stops the answer.

The reading is written by hand. The dictionary's nouns and their broader
kinds become a second local file, made from the same pinned archive.

## Predictions

1. On the opened set, at least 24 of the 42 numbers are right, none wrong.
2. The session gate loses nothing and gains no wrong answer. SVAMP gains
   no wrong answer.
3. On a new author's messages after the freeze, at least 40% of the numbers
   are right.
4. That author finds a wrong answer, most likely a wrong category.
5. The public test, never used while building, gets at least 100 right.

## Rule for installing

Prediction 2 holds, prediction 3 holds, and at most one answer in ten is
wrong on the new author's set.

## First result: not installed

Frozen at `95db5a3`. Predictions 1, 2, 4 and 5 held: 34 of 42 opened
numbers right and none wrong, no gate losses, SVAMP 7 right and none wrong,
and 192 right with 5 wrong on the public questions.

**Prediction 3 failed.** A new author's 40 conversations
(`experiments/counting_b.json`) got 13 of 37 numbers right, or 35%, and 6
answers were wrong. The rule asked for 40% and at most one wrong answer in
ten. Three of the six are about what belongs: a bookshelf is no furniture in
the dictionary, a paper airplane is an aircraft, a hot dog is a sandwich.
Three were read wrongly: "5 bottles of water" left out of the drinks, wine
glasses left out of the drinking vessels, and "3 houseplants: a fern, ..."
counted twice.

The public score, 192, said nothing about this.

Nine older Rust session tests also failed on that build. The gate had shown
no loss, because no gate question covers them: "did I pack" is not "did I
buy", a shopping list is not what a person owns, and the office is not the
kitchen. They were right and the reader changed.

## Second test, registered before it is written

The changes are general: headings, "5 of the marbles", "12 space ones",
pairs, bottles of a drink, toy versions of things, and leaving short plain
lists to the stricter totals reader. All 92 session tests pass. The opened
sets now give 56 of 79 numbers right and 2 wrong.

Two new authors write 40 conversations each, and the results are pooled.
The rule is the same: at least 40% of the numbers right, and at most one
answer in ten wrong. Expected: about half right, and a wrong answer or two
from the dictionary's idea of a kind. If it fails again, counting by the
dictionary alone is not good enough, and this reader is not installed.

## Second result: failed, not installed

Frozen at `aacb7f2`. Two new authors (`experiments/counting_c.json` and
`counting_d.json`) wrote 73 numbers. The session got 22 right, or 30%, and 9
wrong of 31 answers. The rule asked for 40% and one in ten. The guess of
"about half right" was also wrong.

By the rule registered above, this reader stays on its branch. What failed:

- **Meaning.** The dictionary's kitten is no mammal, a comedy is no movie, a
  tulip is no flower, and a hammock is no seat. It also lacks groups people
  make up: things to color with, light sources, siblings.
- **Reading.** Hand-written rules met new wordings in most conversations:
  "I'd love to get a ukulele", "one printer got replaced with a new printer",
  "a rooster last week".

Each round of rules fixed the opened sets (13 to 23 right on the second
author) and did not carry over. A third round would do the same.

One of the nine wrong answers is from the installed totals reader, not this
one. "12 roses, 7 tulips and 5 daisies" gives 17 flowers, and the reply does
not say that tulips were left out. It is in v0.30.0 too.

## Next

Fix that totals answer first. For counting, learn both parts: a small
reader trained on varied lists, and a small judge of "is this one of those"
trained on more than one dictionary. Test on new authors, never on the
public questions alone. The four opened sets are now training or
development data.
