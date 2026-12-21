# Shape search with a single pass over each relation

## Predictions recorded before measurement at ff0af5b

[The writer study](WRITER-PROFILE.md) counted 4,186,860 candidate
orderings in one matcher load. In the current [shape search](../scripts/match_signatures.py)
each candidate relation renders both sides to build a string that is
discarded, then renders them again. Move the relation branch ahead of
the join. Use one fresh slot map per candidate, numbered left to right
on first occurrence, and keep the same enumeration and stable minimum.
Only the untyped ordering key is in scope.

Test the first eight canonical statements in each of four groups in
sorted file and original statement order. Group by one ordering, 2 to
1,023, 1,024 to 4,096 and above the 4,096 budget. Then compare the full
12,777 at this revision if the pilot succeeds. Time the searches alone
in the same process, alternating which runs first on successive rows.
Require identical selected trees including slot names, numeric types
and argument order, and identical rendered skeletons. Above budget both
must return the input unchanged. A control that always returns the
canonical input should fail for at least one real row. Expect at least
a 20% reduction in total shape search time on the full corpus. Keep
every candidate and leave the release tests and production code alone.

## Why a single pass is sufficient

The old untyped key walks a relation left to right and assigns each
previously unseen slot its next integer. On the second walk those slots
already have exactly the indices from the first. The discarded traversal
cannot introduce any other slots. Applying the same argument inside
nested relations leaves the same mapping for later siblings. The
[probe](../experiments/shape_probe.py) renders each side on the first
visit and immediately joins the two rendered sides with the relation
symbol. Each candidate starts with an empty mapping. It uses the
matcher's own numeric formatter and the original punctuation.

The probe uses the same arrangement count, the same ordered list of
candidates and the same stable minimum over strings. Numeric comparison
of placeholder indices would be wrong when the strings contain
`?10` and `?2`. A new sort of tied candidates could change which
original slot or literal is returned even when the rendered text agrees.
The [five small tests](../tests/test_shape_probe.py) exercise these
cases, nested relations, repeated slots, an explicitly empty set of
commuting calls, a 421-digit number, the exact budget and the fallback.

## Method

For each row parse and canonicalize the original anonymized template.
Call `shape_resort` and the shadow search on that same immutable tree,
timing each with `perf_counter`. Include budget decisions, arrangement
generation, key rendering and selection. Exclude file reads, parsing,
canonicalization, the extra count used for grouping, comparisons and
digesting. The probe aborts on any different winner representation or
rendering. It checks representation because ordinary Python equality
can hide a swap of `1` and `1.0`. It also checks the production
rendering of the shadow tree and object identity above budget.

## Results

**All 12,777 selected trees and skeletons matched.** Total isolated
search time fell by 44.3%, exceeding the predicted 20%. Returning the
canonical input without searching would change 3,031 trees and 3,031
rendered skeletons. The pilot is a subset of the full run.

| Scope | Nodes | Candidates enumerated | Ordinary seconds | Shadow seconds | Canonical shape misses |
|---|---:|---:|---:|---:|---:|
| Pilot | 32 | 23,660 | 0.446371 | 0.211278 | 6 |
| Full | 12,777 | 4,186,860 | 80.697939 | 44.980709 | 3,031 |

Of the full corpus, 2,436 nodes had a single ordering, 6,341 had
2 to 1,023, and 1,288 had 1,024 to 4,096. Both searches returned the
original tree for all 2,712 nodes above budget. Those nodes contributed
no enumerated candidates. The full result SHA-256 was
`026eff99bfd374ee84e8d8c203ccd32bda1728f0279f929476b41123ff721e52`.
It covers the UTF-8 Python representation of each tuple of statement
ID, original winning tree and original rendering, followed by LF.

## Reproduction and limits

```sh
python -B -X utf8 -m unittest tests.test_shape_probe -v
python -B -X utf8 experiments/shape_probe.py
python -B -X utf8 experiments/shape_probe.py --full
```

Windows, Python 3.13.12. Each search ran once per row in the full
comparison. The shadow also uses a separate untyped recursive helper,
so the measurement covers the complete replacement key. The comparison
does not isolate the contribution of each implementation detail.
It measures neither typed keys nor the full WRITE stage. No production
change, suite rerun or release policy change followed from this probe.
