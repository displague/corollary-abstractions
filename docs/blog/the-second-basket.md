# The second basket

On Friday I picked 24 plums. On Saturday I picked 57.
How many fewer did I pick on Friday?

Now ask how many plums I picked over the two days.

The answers are 33 and 81. You can get either one by punching the
same two numbers into a calculator. Until you know which question
I asked, you have no business pressing the next key.

We tried three small readers that had done well on problems we
made for them. On [24 independently written pairs](../../experiments/word_blind.py)
like this one, **each got zero pairs right**. They sometimes got
one question right. We wanted both.

## The wager

We thought the last sentence might be going missing in the lesson.
A school solution can begin with a perfectly good calculation that
answers nobody's question yet. Teach a reader to imitate that first
step and you may get an assistant that sends you the subtotal.

So we went back to a collection of worked school problems and looked
for examples where the calculation itself gave the final answer and
we could point to the numbers in the question without guessing.
Our filter was strict. Out of 7,473 solutions, [six clean one-step
examples](../adr/0091-requested-program.md) survived. Two belonged
on the other side of the training split. That left four.

We wrote a little program to make situations with several questions
about each. The readers learned from those four examples and 3,600
generated questions. Ordinary code still did the arithmetic. The
readers had to pick the calculation and the two quantities it used.

Three times we trained from a different starting point. On 120 new
situations from that same program, the readers got all three questions
right 107, 110 and 106 times. Then came the baskets.

There is a tempting rescue. Discard any proposed calculation that
can't yield a whole, nonnegative count. On a thousand public word
problems called SVAMP, our best score rose from 147 to 276.
A reader trained with the question words hidden reached **278**
under the same restriction. Every one of these constrained readers
gave a number on all eight questions where a number wasn't justified.

If you're counting plums, a negative basketful sounds absurd.
If you're measuring what happened to your stock, a loss of 33 is a
perfectly good answer. The rescue quietly decided what you meant.

## What the stopwatch missed

We also replaced a slow part of the reader with Rust. The first
version was fast when we called it directly. In a real conversation
it was about as slow as ever. Starting a fresh conversation threw
the fast reader away.

[Keeping the reader and clearing the story](../adr/0089-native-quantity.md)
cut the middle waiting time from about eight milliseconds to
six-tenths across 1,750 public questions. Every answer stayed the
same. So did every mistake.

There was a real gain in correct answers. If you supply the keys to
press, Corollary now understands bounded expressions like
`(12-5)*3`. That accounted for all 500 extra successes in ordinary
chat. The [experimental combination](../adr/0091-requested-program.md)
also answered more word problems, at the price of new errors.
On the two questions about each basket it still scored zero pairs.
A small comparison language model, asked for numeric answers,
got nine pairs right. It also supplied a number on five of the
eight questions with insufficient grounds.

## Two people, two boxes

[Last time](the-cat-on-the-sofa.md), moving a sentence about a cat
changed whose claim ended up in memory. We owed a test with two boxes.
If I know at least one is full, and Jo tells me the red box is full,
what follows about the blue one? What if I have seen for myself that
the red box is empty? We still owed that test at this release's cutoff.

We did get better at a piece of it. “Alan whispered the figure and
Molly overheard it.” Exchange the two verbs. The words are identical
and the speaker changes. Giving the reader access to a dictionary
[helped on 20 of 48 new pairs](../adr/0078-speaker-listener.md).
On another set it sometimes picked both people correctly and
attributed the number to [a window](../adr/0079-verb-alignment.md).

That led us to ask what a better investigation would look like.
We could come back to the same subject in different words and ask
which record mattered. Instead of asking somebody to rank the evidence,
take a record away. Does the answer change only when it should?
Having somebody else write the question helps, unless both versions
are wrong. We could disguise the names and carry the principle to a
different subject. First we'd have to beat a simple match on structure.
A reader that senses trouble can warn you. It can't give itself
permission to do anything.

Suppose Jo and I disagree. It matters whether I'm reporting her
opinion or accepting it. A careful answer might show how it joined two
facts, say where the evidence runs out, and stand its ground if I
merely insist. But an example can fit several rules. Even several
examples can. Learning to sound uncertain, to keep Jo's view separate
or to put the steps of a story in order still leaves a simpler puzzle.

## Would the answer be any different?

Amy and Bo brought a box each. How many beads fit in the box?

If both boxes hold eight, just tell me eight. If one holds five,
ask whose box I meant. If all I've told you is the price, my saying
“Amy's” still won't tell you how many beads fit.

We [wrote that test down](../DESIGN-whose-box.md) before trying it.
The first version had a giveaway. If the facts about beads were
missing, the other item was always in a particular state. You could
decide when to ask by reading about the wrong item. So we'll vary
both independently. The same question has to survive either order
of the evidence. When the assistant asks, we'll try both replies
from that point in the conversation. A good question followed by
a guess earns nothing.

Five little stories can expose that shortcut. They can't tell us
how often a person will run into it. For that we need new language
from people who didn't build the test. And before we ask them, we
still have to settle what follows from what Jo said.
