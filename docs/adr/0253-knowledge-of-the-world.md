# 0253. Knowledge of the world, read from the shared cache

Date: 2027-01-01. Status: built and turned on. Three of its bars were missed.

Conversation (0252) missed its bar twice. It knew no people, places or events.

## What is built

1. **Simple English Wikipedia** (`wikimedia/wikipedia`, `20231101.simple`, revision
   `b04c8d1`, 157 MB, 241,787 articles, CC BY-SA 3.0 and GFDL). `hf download` puts it in
   the Hugging Face cache. The program reads articles there, one block of 1,000 at a
   time. Nothing of it is copied or comes into Git.
2. **A small index** of titles and opening words, made once by `corollary setup`.
3. **Finding and quoting.** A question finds articles by title and by words, and the
   sentence nearest to it by words, by meaning (MiniLM) and by the kind of answer asked
   for. The reply quotes the sentence and names the article. It writes no facts itself.
   What the person told it, the dictionary and the library come first.
4. **One place for made files**: `assets/corollary` in the Hugging Face cache, shared by
   every worktree. Before, each worktree made its own.

## The test, and its bars

Two new writers, U and V: 40 questions each with the answer, 10 each that no encyclopedia
can answer, and 12 chats of 6 messages. Opened once, after the code is frozen.

- At least 50% of the questions answered right, and at most 15% of the replies quoting
  something that does not answer. Saying "I don't know" is neither.
- At most 2 of the 20 unanswerable questions answered.
- Chats, by two judges: the bars of 0252, 60% good and 5% bad.
- The gate loses nothing and gains no wrong answer. Benchmarks: no more wrong.
- A first answer within a second, and an index under 60 MB.

## Result

U and V were opened once, on commit `7732217`.

| | Bar | Got |
|---|---|---|
| Questions answered right | 50% | **45%** (36 of 80). Missed. |
| Quoting what does not answer | at most 15% | **26%** (21 of 80). Missed. |
| Unanswerable questions answered | at most 2 of 20 | **0**. Met. |
| Chat replies good / bad, two judges | 60% / 5% | **32% / 26%**. Missed. |
| Gate | nothing lost, nothing newly wrong | 3 gained, 0 lost, 0 newly wrong. Met. |
| Benchmarks | no more wrong | unchanged. Met. |
| First answer, index size | 1 s, 60 MB | under 0.5 s, 29 MB. Met. |

The facts were marked by the author of the code against the writers' answers, strictly: a
quotation counts only if the answer is in it. Before this, all 80 were beyond the program.

**A stricter limit mends a third of it, and no more.** Asking for a nearer meaning (0.64
where it was 0.5) was set afterwards, on these same questions: 35 right and 14 beside the
point (18%). On the practice questions it cost three right ones and removed three wrong. It
is in the program, and it needs new questions to be believed. The other 14 score as high as
right ones. Their faults are of understanding: the skull's 28 bones for the body's 206,
a spider that "can still walk with only four legs" for how many it has. A sentence near the
question is not yet an answer. Something must read the sentence and check that it answers.

**Chat did not improve** on 0252 (34% good, 23% bad). Few chats asked for facts. They asked
for a suggestion, a sentence with a given word, comfort, a quick sum in passing. The
program finds and quotes, and cannot compose.

It stays on. It is right more often than wrong, names its article every time, and made up
nothing for the 20 traps.

## Mended afterwards, and so not part of the result

An age read as a rate ("I have 71 olds per day"), a question at the end of a remark,
"wich", a question without its mark, a lost space in a quotation, and the stricter limit above.

## Also from a chat in Codex

- **The clock.** "What day is it?", "next week?", "how many days until Christmas?" are
  worked out from the computer's clock.
- **Equations of one form.** "What equations are the same as this?" lists the matcher's
  groups (`reports/signature_matches.json`), which the first releases had and chat did not.
  For the commonest forms it says what carries over. The other forms have no such line yet.
- A running sum can be squared or rooted. "What's new?" says honestly that there is no news.

## Next

1. A trained reader that decides whether a sentence answers a question. SQuAD 2.0 holds
   such pairs, unanswerable ones included. Its licence (CC BY-SA 4.0) needs a look first.
2. Composing a reply, where the program now only quotes or notes.
3. Live search, asked for by the person. It would send the words of a question to another
   computer, so it must be off until turned on.
