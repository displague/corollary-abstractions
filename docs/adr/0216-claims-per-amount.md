# 0216. Give every reported amount its own item and place

## Before implementation

[0215](0215-checked-totals.md) refused 32 of 33 independently written
reports. Items were usually linked. Every amount received every place.

Read a report as one claim per amount. A claim owns the words between
the sentence or coordination boundaries around its amount: its item,
subject, verb and description. An omitted item, subject or verb comes
from the claim before it. A description never does.

A question then has to be used up word by word. Its item, subject,
verb and description must each match the same claim, including the case
word that introduces a place or person. "To Bea" does not say what Bea
gave. A part needs exactly one matching claim. A total needs every
claim about the item, one action and no overlapping descriptions.

Refuse a whole report with a negation, modal, condition, choice,
comparison, reported speech, an approximate amount, a rate, or an
amount that is part of another. Refuse a total if some clause may hold
an amount that was not read. Any later statement that is not itself a
clear report suspends the claims. The installed learned readers decide
an item only when its spelling is not clearly a noun.

This reader runs only where the session would otherwise decline, so it
cannot replace an existing answer. No Python is added to the product.

Development: the 24 conversations opened in 0215. Test: a different
author after the freeze, then the 1,000 SVAMP problems as a stress
test for wrong answers. Baseline: answer each part question with the
amount nearest to the place it names, ignoring clause boundaries.

Predictions:

1. At least 12 of 47 development numbers, none wrong, no trap taken.
2. All 85 session tests and 21 earlier answers survive.
3. At least 3 right numbers from the new author, and none wrong.
4. The nearest-amount baseline does well on parts. It cannot refuse,
   so it takes traps. Clause boundaries matter mainly for refusal.
5. Some SVAMP answers, right and wrong. A later event worded as a
   report is the likeliest wrong answer.
