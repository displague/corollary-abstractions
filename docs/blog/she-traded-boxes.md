# She traded boxes

Rinva got 32 tiles. Colvi got 56. Then they traded boxes.

It takes eight tiles to make three mosaics. How many can
Rinva make?

Our newest reader said **twelve**. It could even check its work.
Twelve mosaics use 32 tiles. Every one of those tiles was now in
Colvi's hands.

## The question we thought we were asking

[Last time](the-second-basket.md) we left Amy and Bo holding
a box each. How many beads fit in the box? Say eight if both
hold eight. Ask whose box if they differ. If all you know is
what the boxes cost, asking whose box won’t help.

First we had to settle what we knew. Suppose at least one of
two boxes is full. Jo tells me the red one is full. From her
report alone I can tell you what Jo said. I might have my own
reasons to doubt it. So we kept two accounts, one for things
I accept and one for what would follow if I took Jo at her word.

We [checked 64 conclusions](../../experiments/possibilities/README.md)
under those two accounts. Taking every report on faith got a
perfect 32 out of 32 on the second. You needed the first account
to see the nine mistakes.

With the two readings of a box question supplied, the program
could decide when to ask. We changed the facts about an unrelated
item. We tried both possible replies after a question. We even
got [three little readers](../adr/0096-joint-reading.md) to make
408 of 420 decisions correctly on each of two new sets. We were
still telling them the question was about capacity. In ordinary
wording a reader [gave the capacity](../adr/0099-session-questions.md)
six times when asked how many objects were there.

Rinva's question came from trying to take away some of that help.

## What gave the answer away

We taught a network with [13,101 parameters](../adr/0162-learn-assignments.md)
to consider each person alongside each amount. We could now run
the conversation twice, giving the other person the larger share
the second time. One correct answer is easy to get by guessing
who comes first. We counted a pair only when both answers had
the right numbers and units.

| Out of twelve pairs from each writer | First writer | Second writer |
|---|---:|---:|
| New reader, just assigning amounts with the units given | 9 | 3 |
| New reader, complete conversation | 4 | 0 |
| Earlier reader restricted to people actually present, complete conversation | 2 | 0 |

After opening the first set we found a tell. Look at the word
before the second name. Was it “to”, “for” or “upon”? Combined
with mention order, that was enough to assign the amounts every
time. We have no evidence the network used that shortcut. We
do know [the questions let it](../adr/0163-matched-cues.md).

Another writer kept those clues the same even when nobody
had been given anything yet. These were harder stories in
other ways too. You had to follow what happened after an
initial assignment. Sometimes you had to remember the color
of a tag. The new reader gave one wrong answer and left 23
of the 24 answerable questions unscored. None of its three
successes with the units supplied survived the earlier decision
about whether to record an observation.

You can inspect [both sets](../CAPABILITIES.md#replay) together.
The comparison follows each of 22 versions of the program through
the same 2,032 conversations. There’s no prize for picking a
different reader after seeing which problem it got.

## A color is sometimes just a name

In two stories we could recover a lost distinction simply by
remembering that a word we had never seen before was the same
word the second time. Call the colors A and B. Put A on a
person’s tag and A on a stack of boards. Now you can follow the
tag to the boards.

Try that with “larger” and “smaller”. If the first unfamiliar word
always becomes A, you have the very same story either way.
Saving the original words lets the machine tell the sentences
apart. It still needs to find out which word points where.

There are several tempting ways to go from here. Find the same
pattern in another field. Work out what follows under every
combination of conditions. Send the result to a calculator. All
three help once we have the right assignment. A library of
analogies might also find a beautifully matching calculation
about the box Rinva just gave away.

We could keep track of who vouched for each fact, ask which
reading you meant and remember your choice. We could take back
an answer and follow the correction through everything that
depended on it. But both sentences about Rinva were true.
They described different times.

We could say what we assumed, what would prove us wrong or
which step settled the question. We could even repeat the
question back to you in different words. A fluent explanation
of the twelve mosaics might sound very good indeed.

## What did you teach me?

Imagine telling me that, around here, a red mark is called
“tavin” and a blue one “sorel”. I can use your words, repeat
the rule and ask what its exceptions are. I can try to infer it
from examples or ask for help with the example I find hardest.
How do you tell whether my answer actually used the lesson?

We [wrote down a test](../DESIGN-did-the-lesson-matter.md).
Give me the same boxes, the same people and the same question.
Change just what the two new words mean. The answer should
change. Teach the same meanings in the opposite order and it
should stay put. Teach me something else entirely and I should
tell you which meaning I’m missing. Say who took red directly
and I should answer even if you never taught me a word.

We'll ask about both people and check the explanation against
the actual teaching turn. A simple program following repeated
words gets to try first. If it can make every decision, we have
learned something useful about how little machinery this takes.
If the method works only for one writer, we’re back at the word
before the second name.

That still leaves the trade. I’d like to hear “I used the amount
she started with. After the trade she had 56 tiles, enough for
21 mosaics.” First I want to know it can follow a label to the
right box.
