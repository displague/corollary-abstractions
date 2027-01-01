# 0252. A real conversation

Date: 2027-01-01. Status: on by request. The library passed; chat missed its bar twice.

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

## First reading: missed

Frozen at `4f8050d`, opened once. Mean of the two judges, 144 replies each:

| | good | weak | bad |
|---|---|---|---|
| bar | 60% or more | | 5% or less |
| this | 38% | 33% | 30% |
| main | 10% | 87% | 3% |

The library gave the subject asked for in 14 of the 25 it holds (40 were asked). Gate: two gained, nothing lost, nothing
new wrong. Public benchmarks: the same. Message 100 took under 0.1 s.

Main is seldom bad because it nearly always says that it could not read the message.

What was bad, and its cause:

- "I can't do that from here" to "what's the answer" and "kinda tired": the nearest example
  was taken where no deed was asked for. It now needs a word for a deed.
- "You haven't told me that", and then what it was told.
- "whats 9x8", "u", "Mr. Okafor", "quick one, what's 17 times 23": spelling and marks.
- A role that did not end when something else was asked with it.
- "Is a bat a bird?" answered with the club.
- "The law that says ..." was kept as news, because it does not end in a question mark.

## Second try, registered before it is opened

The causes above are mended, with P and Q now practice. Two new writers, R and T, and two
new judges; the same sizes and the same bars.

## Second reading: the library passed, chat missed

Frozen at `26a9bf3`, opened once. Mean of two new judges, 144 replies each:

| | good | weak | bad |
|---|---|---|---|
| bar | 60% or more | | 5% or less |
| this | 34% | 42% | 23% |
| main | 9% | 86% | 5% |

The library: 15 of the 20 subjects it holds (bar 60%), 2 answers about another subject
(bar 2). Passed. Which subjects it holds was looked up by title after the answers were
seen. Gate: three gained, nothing lost, nothing new wrong. Benchmarks: the same.

## Decision

Both are on, because the user asked for the library and for conversation, and because
amounts and proofs do not go through this path: nothing that was right became wrong. It
does not pass for a good talker, and the page that says how to run it gives these numbers.

After the reading these were mended, with R and T as practice and **no new blind test**:
requests wrapped in other words ("could you tell me what the word X means", "remember
that ..."), "not feeling good" taken as good news, a part named in a second sentence,
"it" that names nothing, laws it does not hold, and stock replies about itself given to
questions about something else. How much that helps new people is not known.

Two readings found about the same share of good replies. More patterns will not close the
gap; what is missing is knowledge of the world and replies that are composed.
