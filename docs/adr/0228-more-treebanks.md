# 0228. Retrain the session's word tables on more openly licensed text

Status: registered 2026-12-29, before training.

## Why

Everything the live session learned comes from one treebank of web text,
EWT. [0224](0224-word-roles-in-the-session.md) found that better word
roles help a little. More text could help more. It could also hurt:
counts from other kinds of writing change every threshold.

## Data

| Set | Used for | Licence |
| --- | --- | --- |
| EWT train | training, as now | CC BY-SA 4.0 |
| Atis train, spoken flight questions | added training | CC BY-SA 4.0 |
| ESLSpok train, spoken learner English | added training | CC BY-SA 4.0 |
| EWT, Atis, ESLSpok dev, and PUD | held out | CC BY-SA |

GUM, ParTUT and LinES are left out because their licences forbid
commercial use. Nothing is committed but hashes and counts.

## What will be compared

1. Word roles (`roles.rs`), counted from EWT alone and from all three.
2. The direct-object network (`object_arc.rs`), three seeds, trained on
   each.
3. The whole session with each retrained part, on the session gate.

## Predictions

1. Roles improve by at least 3 points on Atis and ESLSpok, and change by
   less than half a point on EWT and PUD.
2. The object network's precision on EWT dev falls or stays within one
   point.
3. The session gains at most 3 answers, because roles were rarely the
   only thing missing.

## Rule for installing

Install a retrained part only if it gains an answer, loses none, adds no
wrong answer, and does not get worse by more than half a point on EWT
dev. Otherwise keep the current tables and record the result.

## Results, 2026-12-29

**Neither part is installed.** Training takes under three seconds, so the
result is cheap to check again.

Words given the right role, on text neither version saw:

| Held-out text | EWT alone | All three |
| --- | ---: | ---: |
| EWT dev | 90.21% | 89.78% |
| Atis dev | 84.92% | 95.71% |
| ESLSpok dev | 92.64% | 93.24% |
| PUD | 89.57% | 89.05% |

Object links, all three seeds agreeing, precision and recall:

| Held-out text | EWT alone | All three |
| --- | ---: | ---: |
| EWT dev | 60.2%, 63.7% | 59.7%, 63.1% |
| Atis dev | 55.6%, 66.5% | 82.8%, 89.3% |
| ESLSpok dev | 65.8%, 78.1% | 69.0%, 83.3% |
| PUD | 57.9%, 63.4% | 56.3%, 62.4% |

In the session, the retrained roles **lose one answer and gain none**.
The retrained object network changes no answer. SVAMP stays at 5 right.

- **1 half held.** Atis gained 11 points. ESLSpok gained 0.6, not 3. PUD
  fell by 0.52, just over the half point predicted.
- **2 held.** Precision on EWT dev fell by half a point.
- **3 held**, with no gain at all.

More text makes the tables better at the kind of text that was added and
slightly worse at everything else. These tables are not what stops the
session from answering. A reader for the missing kind of sentence is, as
[0227](0227-rates-in-the-session.md) shows: it took one set of questions
from none right to more than half.

The two measuring tests are in commit `8ce39e3`. They were removed after
this record because nothing in the session uses them.
