# 0239. A lighter dose of turning words

December 30, 2026. Registered before the final training and before any new
writer's story was read.

Full practice on turning words lost on ASDiv-A. A lighter dose, three turning
and two matched pairs beside each batch of 32, was level there and better on
everything else ([0238](0238-choose-on-what-people-wrote.md)). Those were scores
of networks alone.

The bar is 0.84, chosen without ASDiv-A: on kept-out MAWPS and GSM8K problems,
the two left-out authors and the one-fact stories it has 1,352 right and 204
wrong, where today's recipe at 0.9 has 1,294 and 234. The final three networks
use all practice, with seeds 1, 2 and 3. No other version will be built if this
one fails.

## It is installed only if, through the built session

1. Two new writers, 480 one-fact messages, opened once after the reader is
   committed: at least 10% more right than the installed reader.
2. The same: no more wrong.
3. ASDiv-A: at least 700 right and at most 29 wrong. Installed: 709 and 29. It has
   been looked at once for this recipe, so it can stop the reader but is weak
   evidence for it.
4. SVAMP: at least 211 right, and no larger share of its answers wrong than
   installed, 64 of 275.
5. The gate: at most 57 wrong, and right minus wrong at least 649.

I expect 1, 4 and 5's second half to hold, and 2, 3 and the gate's 57 to be close.

## Result: not installed

Frozen at `70067ec`, then tested once through the built session.

| | Installed | Lighter dose | Target |
|---|---|---|---|
| Two new writers, 480 messages | 179 right, 48 wrong | 203 right, 46 wrong | **met**, 13% more |
| ASDiv-A | 709 right, 29 wrong | 705 right, 33 wrong | **missed** on wrong |
| SVAMP | 211 right, 64 wrong (23%) | 235 right, 97 wrong (29%) | **missed** on share |
| Gate | 706 right, 57 wrong | 695 right, 58 wrong | **missed** on both |

My expectation that SVAMP and the gate's difference would hold was wrong.

A changed word was followed 11 times in 60 on the new writers, against 9. The
practice was meant for exactly that and hardly moved it. The gain is again with
idle facts, 59 against 42 of 120.

On ASDiv-A 86 right answers went silent and 81 silent ones came right. Three
rounds of practice ([0235](0235-does-the-story-answer-this.md),
[0237](0237-stories-that-turn-on-a-word.md), this one) have each moved which
stories the reader is sure of without making it better overall. As registered, no
other version of this recipe will be built. More practice of this kind for the
same network is not the way to follow a changed word.

The branch is back on the installed reader. All 1,437 one-fact messages are in
`experiments/one_fact.json`, all opened, so they can guide work but not test it.
