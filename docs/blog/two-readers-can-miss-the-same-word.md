# Two readers can miss the same word

> Trip budget is $900. Flights came to all but $385. What's left in my budget?

Read quickly, and it is a subtraction: $900 less $385 for the flights, so $515. Read
it again. The flights took everything *except* $385, so $385 is what's left. Our
assistant said $515.

So we did what a careful office does. We hired a second reader.

## The second pair of eyes

The first reader is a small network that had practised on thousands of story
problems. The second had the same practice and a different upbringing: another team
built the network it started from. The rule is simple. If both pick the same
calculation, we answer. If they are each sure of something else, we show you both and
ask. Otherwise we say nothing.

On a public set of 1,217 problems, wrong answers fell from 29 to 15. On another, of
1,000, they fell from 64 to 39. Right answers went up as well, which surprised us:
two readers who agree can each afford to be a little less sure.

## The test it failed

Before looking, we had written down five conditions. Two writers who had never seen
the project wrote 480 messages, many of them made to turn on one word or one missing
fact. Mistakes had to fall by a quarter, from 54 to 40.

They fell to 48.

Of those 48, 42 were of two kinds. Either a word had changed the story, like "all
but" or "at least", or the story no longer said enough to answer. The two readers did
not cover for each other there. They made the same mistake together.

Two people who learned to read from the same books skim the same way. A second opinion
only helps with the mistakes you do not share.

We installed it anyway, because it was better nearly everywhere else, and wrote down
that the rule had not been met.

## The list that looked perfect

If neither reader notices "all but", why not just look for it? We made a list: *all
but*, *at least*, *unevenly*, *some of*, *others*. When the story has one and the
calculation ignores it, ask.

On the stories we had studied to write the list, it stopped 22 mistakes and not one
right answer.

| Stories | Mistakes stopped | Right answers stopped |
|---|---:|---:|
| The ones we wrote the list from | 22 | 0 |
| All the others | 10 | 41 |

On everyone else's stories it silenced four right answers for each mistake. On the
two public sets it caught none of the 54. "She baked about 12 rolls" is a fine way to
say 12.

The words were never the trouble. "Some" matters in one story and not in the next. A
good reader feels the difference because taking the word out would change what
happened. Neither the list nor our readers do that yet. We did not build it.

## What did get better

In the last release the assistant could answer 3 of those 1,000 public problems. Now
it gets 234 right and 39 wrong, in the chat and for any program connected to it. It
finally counts tulips as flowers. You can also [talk to it from Codex](../CODEX.md),
if you want to find its mistakes yourself. Try "all but".

## Taking something back

One thing on last time's list did not get done, and it was the one in the title of
the plan. You still cannot take back something you said.

While testing for this release we noticed why it will be harder than we thought. Tell
it you have nine lemons, ask it a story problem, then ask about the lemons. It has
forgotten them. A listener who can't remember what you said can't take it back
either.

So that comes first now: remember everything, then let you withdraw one thing and
keep the rest. [The test](../DESIGN-take-that-back.md) is the one we wrote last time,
unchanged. In 200 conversations we withdraw one earlier sentence and check the number
that should move. We also try the lazy version, which crosses out the fact and
rethinks nothing. If that passes too, our test was too easy, and we will say so.
