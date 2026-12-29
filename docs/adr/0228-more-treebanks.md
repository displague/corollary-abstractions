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
