# ADR 0256: Ask both searches, and trust a sentence that both choose

Status: registered 2027-01-01, before the two new sets were opened.

## Why

[ADR 0254](0254-does-it-answer.md) missed by one answer. Its readers and the search by rules were
each right on 8 questions where the other was not. On those opened questions the rules were right
and the readers refused mostly where **both had chosen the same sentence** and the readers were
just short of their limit.

## What

Both choose. The readers' sentence is given if they are sure of it, as before. It is also given if
the rules chose the same sentence and accept it, and the two are sure enough together (3.1).
Nothing was trained for this. On the 207 opened questions it brings back the strings of a violin,
the country of the Great Barrier Reef and the patent of the ballpoint pen, and adds no wrong one.

Where the two choose different sentences the readers decide. Preferring the article that the
question names was tried on paper: it mended one answer and broke another.

## Bars

80 questions and 20 that nobody can answer, by two new writers (y and z), marked by two judges who
do not know which program is which. Against the same program without the readers, by both judges:

1. Right: no fewer.
2. Right less beside the point: at least 6 better. ADR 0254 would have missed this, with 5.
3. Beside the point: at most 8 of 80.
4. Of the 20 that nobody can answer, at most 2 answered.
5. An answer within a second on this computer, once it is warm.
6. The session gate loses nothing and has no new wrong answer, and no benchmark falls.

**If it misses, it is not installed.**
