# 0230. A learned judge of what belongs to a kind

December 29, 2026.

Tell the session "12 roses, 7 tulips and 5 daisies" and ask how many flowers.
v0.30.0 says 17, and does not say that it left the tulips out. The pinned
dictionary has no link from tulip to flower, at any distance. [Counting
failed](0229-counting-in-the-session.md) for the same reason with kittens,
comedies and hammocks.

## The change

1. **Learn the missing links.** One small table gives each noun a row of
   numbers as a thing, and each kind a row as a kind. Their product says how
   likely "a tulip is a flower" is. It learns from links the dictionary
   states and from everyday lists by ten authors who were told only to write
   categories with things that do and do not belong. A dictionary pair is left
   out, as neither true nor false, when there is no link but the thing's own
   definition mentions
   the kind. The word meanings come from MiniLM (Apache 2.0). It is used once
   to build the table and never at run time.
2. **Say what was left out.** A total of a kind names each thing it did not
   count. When the judge cannot tell, the reply gives both numbers and asks.

The dictionary's own "yes" always stands. The judge can only add.

## How it was chosen

Five generations of four settings each. A generation keeps the three best on
kinds *and* things that training never saw. This is the selection step that
Dynamic Diversity used for its shared core: judge parents on worlds they were
not trained in. The two thresholds come from the four opened counting sets.

The first build learned from the dictionary alone. It ranked development
pairs well but found almost none of the missing links with confidence. The
everyday lists were added then, before the hidden list was opened.

## Registered before the hidden list was opened

A new author, who saw none of this, wrote 24 everyday kinds with four things
that belong and four that do not, some of them close. The list is unopened as
this is written.

- Dictionary alone: 45 to 65% of the true links found.
- Dictionary with the judge: at least 15 points more.
- False links called true: at most 4% (4 of 96).

Pairs that also occur in the ten authors' lists are counted separately, and
the last two must hold without them.

Install the judge if the last two hold. If not, install only the second
change, which needs no judge: name what was left out.

In the session gate, no lost right answer and no new wrong one.

## Results

The hidden list, opened once (`experiments/kinds_blind.json`):

| | True links found | False links called true |
|---|---|---|
| Dictionary alone | 66 of 96 | 3 of 96 |
| Dictionary with the judge | 87 of 96 | 3 of 96 |

The judge added 21 true links and no false one. My first prediction missed:
the dictionary alone found 69%, not 45 to 65%.

Most of these pairs also occur in the ten authors' lists, because authors pick
the same everyday words. On the 51 pairs that do not, the dictionary found 11
of 19 and the judge 14 of 19, a gain of 16 points. One of 32 false links was
called true, by the dictionary. Both conditions hold, so the judge is installed.

"12 roses, 7 tulips and 5 daisies" now totals 24. With 4 snorks among the
animals, the reply gives both numbers and asks. The session gate lost nothing
and gained no wrong answer. Seven new rows keep this behaviour.

## Later the same day

Twenty more authors wrote lists, ten of phrase kinds ("things with wheels")
and ten of everyday ones. The judge now stores what the thirty authors said
exactly, and other names for a kind. Their majority comes first, then the
dictionary, then the learned score. A pair they dispute is asked about.

On `kinds_blind.json` this finds 92 of 96 true links and calls no false link
true. That list was already open, so this is a development score and not a new
hidden test.

"People" is kept apart: women and teachers are both people and may be the same
ones, so only the dictionary decides there.
