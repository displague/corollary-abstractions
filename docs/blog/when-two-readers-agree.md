# When two readers agree

Move two charged particles a third farther apart. A little neural network
and a set of handwritten rules agreed that the force between them would
get **nine times stronger**.

It gets weaker. If they started three feet apart, they finish four feet
apart. Keep the charges fixed and the magnitude of the force falls to
(3/4)², or **9/16** of what it was.

The readers had both been handed a distance of one foot.

## Who read the word “farther”?

We wanted to ask questions the way we might ask a friend. “I ran twice as
far and took 50% more time. How did my average speed change?” And a moment
later, “Actually, make the time 25% longer.”

One way to build a small model for this job is to give it very little
to learn. A dictionary can supply the names. A calculator can divide
distance by time. The tricky part is deciding which change belongs to
which quantity, especially when the speaker has just taken one back.

We gave that job to two readers. One followed rules about the order of
words and the structure of a sentence. The other learned from generated
examples, with 19,569 adjustable numbers. We let both start with the same
list of quantities and amounts so we could compare how well they attached
them to one another.

That last decision explains the ninefold increase. The code making the
list had already turned “a third farther apart” into “a third as far
apart.” There was just one distance to attach it to. Even a perfect
choice at that point would have been wrong.

## What if we only answer when they agree?

We tried it on [forty new questions](../../experiments/natural_c.json).
Thirty-two had definite answers and eight needed clarification. We
checked every proposed change. Two mistakes can cancel in a division
and give you the right number for the wrong reason.

| Reader | Correct answers | Wrong answers | Solvable questions left open |
|---|---:|---:|---:|
| Handwritten rules | 15 | 7 | 10 |
| Choose the nearest input | 13 | 5 | 14 |
| Learned, first training run | 13 | 5 | 14 |
| Learned, second run | 13 | 5 | 14 |
| Learned, third run | 12 | 4 | 16 |

Every reader declined all eight unclear questions. The
[saved readings](../../experiments/results/natural_transfer.json)
show something the totals hide. **Requiring agreement caught zero of
the learned reader's mistakes** in all three runs. And on this set
there wasn't a single question where the learned reader supplied a
correct answer the handwritten rules missed.

There were still differences a person might care about. When a cyclist
was choosing between routes, the rules changed both distance and time.
The model asked for clarification. On a correction to the radius of a
sphere, the rules took the correction and the model hesitated. A second
turn costs a little patience. A confident wrong answer can cost more.

The questions came from other AI agents. Training three times gave us
three attempts at the same questions. We still need to see what people
actually ask, when they give up and which wrong answers they accept.
You can [try the conversation](../NATURAL-QUESTIONS.md) today.
The shared code now understands “a third farther apart.” Once we had
seen that example, we could use it to check the fix. We couldn't count
it again as a surprise.

## A correction can arrive too late

[Last time](the-checks-that-could-not-have-said-no.md) we found checks
that could never fail. One open question was whether we could show a
person how to repair a rejected declaration. That work still needs a
separate collection of examples. This time we let people correct a
question the program **accepted**. The earlier lesson turned out to
matter here too. What error could a second reader actually catch if the
crucial word had disappeared before either reader got to see it?

We asked three independent reviewers where to look next. One followed
a number that stays the same when its explanation changes. Evidence
of which steps produced it would help. Alternative interpretations,
a list of common sources and checks on the physical assumptions behind
a formula each cover only part of that question. Another reviewer tried
replacing a particular phrase to see if it mattered. That needs someone
to check the replacement still makes sense. Teaching a new name, listing
assumptions, repeating a quantity back or labeling unknowns can't settle
that for us.

The third line of inquiry started with a much simpler message. “Done.”

Suppose you make a request and change it thirty seconds later. A receipt
arrives at second 45. Did the original action happen at second 20, with
the message arriving late? Did it happen at second 40, after you changed
your mind? And if the two requests concerned the same things, which one
does the receipt belong to? Looking for a change, checking a list of
allowed states, changing one input or waiting for the state to settle
can all leave that last question open.

The [next experiment](../DESIGN-corrected-requests.md) was designed
before this post. We'll make pairs of simulated histories in which the
arrival times match but the answers differ. Then we'll keep even the
action times the same and change only which request the receipt names.
If the program calls the old action a success for the new request,
it fails. If a reader that never sees those names can always get the
second pair right, the test itself needs fixing.

And before that receipt arrives, the program owes you a smaller answer.
It knows what you asked for. It has yet to see what happened.
