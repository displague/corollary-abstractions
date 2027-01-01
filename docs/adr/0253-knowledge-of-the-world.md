# 0253. Knowledge of the world, read from the shared cache

Date: 2027-01-01. Status: registered before the code.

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
