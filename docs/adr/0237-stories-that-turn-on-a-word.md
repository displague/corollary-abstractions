# 0237. Practice on stories that turn on one word

December 30, 2026. Registered before any training.

The story reader follows a changed number every time and a changed word 7 times
in 41 ([0236](0236-one-fact-at-a-time.md)). Its practice hardly ever shows the
same numbers and the same question needing two calculations, so nothing taught it
to look for the word that decides.

Four new writers each write 60 groups. A group is one story whose calculation is
turned by a word or two, with an idle fact and another order as well. No writer of
the tests writes practice, though all are the same kind of model.

Choices are made on the opened stories of 0236 and on the two authors left out of
practice. The pairs of 0235 may be added if they help there. The confidence bar
is chosen there too.

## Predictions, through the built session

On the two held-back writers of 0236, 480 messages, opened once after the reader
is committed:

1. Versions with a changed word: at least twice as many right as the installed
   reader.
2. All versions together: at least 10% more right.
3. All versions together: no more wrong.

Elsewhere:

4. ASDiv-A: at least 700 right and at most 29 wrong. Installed: 709 and 29.
5. The hidden questions of 0235, now opened: at most 20 wrong or answered without
   an answer. Installed: 20.
6. The gate: at most 57 wrong, and right minus wrong no lower than 649.

It is installed if 2, 3, 4 and 6 hold. Before it is, the installed reader is also
tried at other bars, as in 0235. If one of those does as well, it is not installed.

## Frozen

Three versions were compared with one network each, then the best with three:
eight turning pairs and four pairs from 0235 beside each batch. At a bar of 0.86
it has 937 right and 163 wrong on the opened stories and the authors left out,
where the installed recipe at 0.9 has 909 and 174. The final three networks use
every practice author, so they cannot be scored on those. SHA-256 of
`story-reader-v3.bin`:
`70110cb51cd448f7ecab2483e4409004de856fc450415f0fb018ac93a6c4f0da`.

## Result: better on new writers, worse elsewhere, not installed

Both readers through the built session.

| | Installed | Practised on turns |
|---|---|---|
| Held-back writers, 480 messages | 209 right, 50 wrong | **245 right**, 51 wrong |
| Of those, a changed word, 60 messages | 8 right, 22 wrong | 12 right, 23 wrong |
| ASDiv-A | **709 right, 29 wrong** | 681 right, 35 wrong |
| SVAMP | 211 right, 64 wrong | 238 right, 91 wrong |
| Gate | 706 right, **57 wrong** | 713 right, 64 wrong |
| Hidden questions of 0235 | 55 right, 20 wrong or needlessly answered | 49 right, 9 |

1. At least twice as many changed words right: **missed**, 12 against 8.
2. At least 10% more right: **held**, 17%.
3. No more wrong: **missed** by one.
4. ASDiv-A at least 700 right and at most 29 wrong: **missed** on both.
5. At most 20 wrong or needlessly answered in 0235: **held**, 9.
6. Gate at most 57 wrong, right minus wrong at least 649: **missed**, 64. The
   difference held exactly, 649.

Three of the four conditions for installing it failed. The other bars of the
installed reader were therefore not tried.

## What was learned

- The network can learn turning words. It went from about half of the turned
  practice stories to all of them. Little of that reached new words: 1,200
  messages taught those stories more than the habit of looking.
- Most of the gain on new writers was elsewhere, with idle facts and reordered
  ones, where the installed reader mostly stays silent.
- The choice was misled. The opened stories and left-out authors promised fewer
  mistakes at more answers. They come from the same kind of writer as the
  practice. ASDiv-A was written by people and disagreed, as it did in 0235.
  The next choice needs human-written problems kept out of practice. Part of
  GSM8K and MAWPS, now all practice, could serve.

The branch is back on the installed reader. The frozen trainer, its practice and
the Rust pins are at commit `76c8b17`. All 957 one-fact messages are in
`experiments/one_fact.json`.
