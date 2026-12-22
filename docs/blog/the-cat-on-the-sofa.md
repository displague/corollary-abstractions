# The cat on the sofa

Nora says a container can hold five apples. You know the cat
sleeps on the sofa. Which of those things did you vouch for?

We gave a small experimental reader those two statements.
It told us Nora was the source of the number and left the
record alone. We moved the sentence about the cat to the
front. This time the reader saved five apples as fact.

Here is the actual wording, including the name we made up
for the container.

> Nora claims that Quentin's ruzidock can hold exactly 5 apples.
> I know that the cat sleeps on the sofa.

The calculation needed to answer a later question about
capacity takes no time at all. The costly mistake happened
before anyone asked.

## What we owed

[Last time](when-two-readers-agree.md), two readers agreed
on a wrong interpretation. We asked how someone could tell
whether a correction had taken effect if a receipt arrived
late. The experiment that would settle that question still
needs independent histories and labels. We built a timer
simulation and explored conversational corrections. Neither
establishes which request a receipt belongs to.

Working on what a person can actually say exposed an earlier
problem. What if there was never an instruction to change the
record in the first place?

## A result that got smaller

We asked two AI writers to invent unfamiliar objects. Each writer
gave us twelve families of examples. Move a denial, a doubt,
an assumption or a speaker from a statement about capacity
to a statement about something else. The words stay the same.
The correct response changes. To earn a point the reader has
to handle both conversations and answer the follow-ups.

With a signal for sentence boundaries, the chat system completed 64 of
96 pairs. Then we noticed that in 94 pairs the shorter
sentence about the amount was the one to believe. That trick
requires seeing both variants together. It told us something
about the test, without telling us what the model had learned.

Two new writers kept sentence lengths fixed too. The system
got 34 pairs. We ran those same cases with the sentences
exchanged. It got 33.

| What happened to the 96 pairs | Pairs |
|---|---:|
| Passed in both orders | 16 |
| Passed only in the original order | 18 |
| Passed only after the exchange | 17 |
| Failed both ways | 45 |

The [one-point difference](../adr/0073-qualifier-order.md)
hid 35 changed outcomes. The cat was one example. On two
other turns, the reader replaced an existing answer with
a guess. We kept it out of everyday chat.

## A question with two good answers

We asked for independent advice. One group suggested
showing what a correction would change. That would help
separate a mistake about a word from a mistake about an
object. Storing a word, transferring a pattern, writing
a plan and checking its arithmetic all depend on having
understood what the person meant.

Another group asked which disagreements actually matter.
Different observers might notice different things. We
could lower our trust after an error or trace the claims
that depended on it. The simpler question was what we
could conclude if we took the speaker at their word.

A third group imagined two identical objects passing out
of sight. A name given to a shared surprise, a missed step,
a changed price or an analogy with a remembered day could
all help someone explain an experience. A fixed list of
ways of speaking would make the speaker do the work.
What stuck was the pair of identical objects. Sometimes
both stories still fit everything you saw.

[The next test](../DESIGN-what-follows.md) starts with two
boxes. Jo says the red one is full. You tell me at least
one is full. Is the blue one full?

It could be. It could also be empty. We will require the
computer to show a possibility for each answer. Then you
tell it the red one is empty. The blue one must be full.
Accept Jo's report as well and the statements conflict.

There are only four ways to fill or empty two boxes.
Someone else can check them all. If the computer silently
accepts Jo's report, loses an alternative or treats a
contradiction as permission to answer, it fails. Then we
can ask the harder question separately. Did it understand
which statement was yours?
