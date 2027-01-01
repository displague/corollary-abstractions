# 0252. A real conversation

Date: 2027-01-01. Status: registered before the code.

**What is wrong.** In the user's first real chat it answered sums, and then said "I couldn't
establish a supported reading from this conversation" to "Let's chat", "What are you, a
robot?!", "What's the law of thermodynamics?" and "Sally sells seashells by the seashore".
It lost "that many tomatoes". After 12 messages it stopped.

**The user's direction.** Fully conversant, like the android and the protocol droid of the
films: exact, with a sense of itself, of other people and of who owns what; able to take a
role; drawing on outside data. Not passing itself off as a person. No language model answers
for it.

## What is built, all in the Rust session

1. **Meaning.** The published MiniLM (Apache 2.0), unchanged, turns a message into a point.
   A message means what the nearest of our examples means, if it is near enough. This
   replaces more phrases, which fell by a third or more on new writers in ADRs 0248 to 0251.
2. **The library by meaning**, and on by default (the user's decision).
3. **A word core.** Open English WordNet (CC BY 4.0), read from the pinned archive that is
   already on disk: what a word means, what kind of thing something is, its parts, its
   opposite, other words for it, and which word a description fits. It is never distributed here.
4. **A self.** What Corollary is, can do, remembers and lacks, said the same way each time.
5. **Statements it was told**, with who said or thinks them and who owns what. "Who sells
   seashells?" is answered from them. What someone thinks is never given as a fact.
6. **Roles.** It can speak as someone, and says so when asked who it is. A role changes the
   wording and never an answer.
7. **No 12-message end**, and a reply that says what it did not follow.

All of it speaks only where the session had nothing to say. Sums, counts, rates, stories and
proofs go first and are not changed.

## The tests, set before the code

Two new writers, P and Q, each write 12 chats of 6 messages (144 messages) and 20 library
questions. Two judges who know nothing of the program mark every reply: good, weak, or bad
(untrue, or nonsense here). The program of main (`5feedca`) is marked beside it, unnamed.

- Chats: at least 60% of replies good by the mean of the judges, and at most 5% bad.
- Library: 60% of the subjects it holds, and at most 2 answers about another subject.
- The gate loses nothing and has nothing new wrong. Public benchmarks: no more wrong answers.
- 100 messages in one chat, and the last reply within a second through the server.

If the chats miss, what fails is switched off or said plainly here. The writers' files are
opened once, after the code is frozen in a commit.
