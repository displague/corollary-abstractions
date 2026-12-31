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
