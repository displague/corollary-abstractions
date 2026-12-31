# 0244. A second reader on a different base

December 31, 2026. Registered before any training or score.

[0240](0240-the-reader-sets-its-own-practice.md) and
[0242](0242-when-skills-disagree.md) both end at the same place: more practice for
the story reader does not teach it what it misses, and nothing else speaks where it
is wrong. This asks whether a reader built on a different network is wrong about
different stories.

The base is `sentence-transformers/all-mpnet-base-v2` (Apache 2.0, 12 layers of 768,
`model.safetensors` sha256 `78c0197b…5658`). Ours is MiniLM, 6 layers of 384. The
practice, the ends, the number of steps and the scoring stay those of today's
reader. The encoder's rate is 3e-5, usual for a network of this size, and is not
tuned. Three networks.

This is a trial outside the session, on questions already opened. It decides only
whether a Rust version is worth building.

## Two ways to use it

- **Agree.** Answer only when both readers' first answers are the same, as sure as
  the less sure of them. Otherwise ask.
- **Average.** Put the six networks' judgments together.

## The comparison that matters

A second reader of any kind may help. So each way is also tried with three more
MiniLM networks trained the same with new seeds, and with the lighter-practice
MiniLM of [0239](0239-a-lighter-dose.md). MPNet has to beat both.

## It goes on only if, in one of the two ways

1. Over the kept-out MAWPS and GSM8K problems, the two authors and the one-fact
   stories, it makes at most 148 mistakes where it has as many right as today's
   reader has at 0.9. Today's makes 252, and 148 is the target 0240 missed. A set
   where it cannot reach that many right is a failure.
2. That is at least a fifth fewer than the better MiniLM second reader makes when
   used the same way.

Also reported, and not a condition: MPNet alone, how many of today's confident
mistakes each second reader answers differently and how many right answers it
would question, and the changed words in the one-fact stories.

I expect MPNet alone to beat today's reader, averaging to pass 1, and 2 to be close.
I expect changed words to stay under 57 of 147.

## Result, December 31, 2026: both conditions met, both ways

Mistakes where each way has as many right as today's reader has at 0.9. The
baselines, 252 and 172, repeat 0240's exactly.

| Reader | MAWPS | GSM8K | Two authors | One fact | Total | Changed words, right of 147 |
|---|---|---|---|---|---|---|
| today's | 16 | 60 | 70 | 106 | 252 | 24 |
| lighter practice alone | 12 | 27 | 59 | 74 | 172 | 38 |
| MPNet alone | 5 | 38 | 28 | 67 | 138 | 32 |
| agree, new MiniLM seeds | 20 | 50 | 57 | 107 | 234 | 23 |
| agree, lighter MiniLM | 14 | 26 | 56 | 71 | 167 | 29 |
| **agree, MPNet** | 6 | 26 | 15 | 82 | **129** | 27 |
| average, new MiniLM seeds | 17 | 50 | 51 | 102 | 220 | 23 |
| average, lighter MiniLM | 13 | 28 | 46 | 71 | 158 | 30 |
| **average, MPNet** | 4 | 25 | 16 | 81 | **126** | 27 |

- **Condition 1** allowed 148: 129 and 126.
- **Condition 2** allowed 133 for agreeing and 126 for averaging: 129 and 126.
  Averaging passes with nothing to spare.

Of today's 259 mistakes and 1,453 right answers at 0.9, at any sureness:

| Second reader | Mistakes it answers differently | Right answers it answers differently |
|---|---|---|
| new MiniLM seeds | 4 | 15 |
| lighter MiniLM | 20 | 43 |
| MPNet | 89 | 24 |

All expectations held. New seeds of the same network repeat the same mistakes. A
different network does not. The word that changes a calculation is still missed.

### Looked at afterwards, so weaker evidence

One MPNet network beside today's three makes 138, 142 or 149 mistakes by agreement,
depending on the seed, and 135, 151 or 151 by averaging. Three give 129 and 126.
MPNet alone, at 138, is close to the pair, but one network of it alone makes 212 to 219.

### What this does not show

These questions were all opened before. The lighter practice also looked good on
them and then lost on ASDiv-A (0239). Nothing here ran in Rust or through the
session, and MPNet needs about eight times MiniLM's arithmetic for each network.

## Next

Teach `encoder.rs` to run MPNet, train on all the practice, and let the second
reader agree or ask. Agreement is preferred: it passed with room, holds with one
network, and leaves the installed reader as it is. It is installed only if it then
passes through the built session on writers nobody has opened.
