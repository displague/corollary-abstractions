# 0245. Two story readers must agree

December 31, 2026. Registered before the final training, and before any new
writer's story was read.

[0244](0244-a-second-reader.md) found that a reader on MPNet is wrong about different
stories. This puts one in the session.

## What the session does

- Today's reader goes first and is not changed. If nothing it offers could lead to
  an answer or a question, the second reader is not run.
- **Answer** when the first choice of both is the same and each is at least 0.85
  sure of it.
- **Ask** when the two together put 0.85 on two answers and at least 0.15 on the
  second. That is today's rule for one reader, with their chances averaged. When each
  is sure of something else, the person is shown both.
- Otherwise say nothing, as today.
- Without the second file, the session behaves as it does now.

One MPNet network, not three, because each costs about eight times a MiniLM one. It
is trained on all the practice today's reader had, with seed 1.

The bar is 0.85, the highest of eight tried at which each of the trial's three
networks has at least as many right as today's. On those opened questions today's
reader has 1,453 right and 259 wrong. With one of them beside it: 1,508 to 1,517
right and 160 to 176 wrong. So I expect about a third fewer mistakes, not the half
that 0244 found with three networks and the bar moved for each set.

## It is installed only if, through the built session

1. Two new writers, 480 one-fact messages, opened once after the reader is
   committed: at least a quarter fewer wrong than the installed reader, and at least
   95% as many right.
2. ASDiv-A: at least 695 right and at most 24 wrong. Installed: 709 and 29.
3. SVAMP: at least 205 right and at most 55 wrong. Installed: 211 and 64.
4. The gate: at most 57 wrong, and right minus wrong at least 649.
5. A story that needs both readers is answered in half a second or less, at the
   median, on this laptop's processor.

If it fails, no other bar or seed will be tried on these tests.

I expect 1, 3 and 4 to hold, and 2 and 5 to be close.

## Sealed

The two writers' files, before anyone read them. SHA-256:
`1740d9629a7f0f48edbe2e4671bbabe9b6ec588e24856592d2bf30aaede4dd34` and
`5fa43e5d690e22086e4c979ee7220a57c6c70fc2a862aeba0e75207ca8b63fe3`.

## Frozen

`story-second-v1.bin`, 110 MB, SHA-256
`f5fb198b47978bead05a983402d2c603bb21684d72f6f0d263a450681223d553`. Python and Rust
read the same file with a largest difference of 0.000004 over 400 practice stories.
On the 1,437 opened one-fact stories, through the built session, the installed
program has 616 right and 145 wrong and this one 635 and 111.
