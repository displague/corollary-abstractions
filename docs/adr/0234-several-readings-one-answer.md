# 0234. Several readings, compared by their answers

December 30, 2026.

Plain chat still answers word problems with Python networks that the shared
session does not have. On SVAMP they add 16 right answers and 81 wrong ones.
The session itself reads each message with a row of readers, and the first
one to accept wins.

## The change

1. **Read once.** A trained encoder reads the message and judges three things:
   can it be answered, is each amount needed, and how does each pair of
   amounts combine (sum, difference, product or quotient, and which way).
2. **Build every calculation.** Those judgments allow many calculations. Rust
   builds them all, up to seven amounts, and works each out exactly.
3. **Compare answers, not parses.** Different calculations with one answer
   support each other. A clear winner is given with its working. Two close
   ones become a question that names both, and the next message can pick one.
   This takes up the parked check from v0.15: a question must name rival
   answers that exist, and the reply must remove one.
4. **Then retire.** The Python word-problem networks go if this does better on
   the tests below. Only our own readers count. A language model behind the
   chat never justifies removing anything.

The encoder never calculates. It is three MiniLM copies (Apache 2.0), trained
apart, whose judgments are averaged. The practice is GSM8K's training split
and MAWPS, minus anything close to ASDiv-A or SVAMP, and 2,880 items by eight
authors.

## How it was chosen

With two whole authors left out, one network got 80% of the calculations
right but was often sure and wrong. Averaging three, softer labels, and
practice in which a needed amount becomes "some" cut the wrong answers at a
confidence of 0.8 from 77 to 24, for 395 right of 657.

## Registered before the tests were opened

Two new authors wrote 120 messages each. ASDiv-A is public, was never trained
on, and its answers have not been scored with this reader. SVAMP was used in
earlier development, so its score is only reported.

- New authors: at least 50% of the answerable messages answered correctly, and
  at most 6% of all messages answered wrongly.
- ASDiv-A: at least 55% right and at most 8% wrong.
- On each, more right and fewer wrong than the Python networks.
- The session gate loses no right answer and gains no wrong one.

Retire the Python networks if the third and fourth hold.
