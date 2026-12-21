# Shape search with a single pass over each relation

## Predictions recorded before measurement at ff0af5b

[The writer study](WRITER-PROFILE.md) counted 4,186,860 candidate
orderings in one matcher load. In the original [shape search](../scripts/match_signatures.py)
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

## Original comparison at 6d1615c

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

## Reproduce the original comparison

The measurements used the matcher at `ff0af5b` with the probe later
committed at `6d1615c`. Use that latter revision to reproduce the pair.

```sh
python -B -X utf8 -m unittest tests.test_shape_probe -v
python -B -X utf8 experiments/shape_probe.py
python -B -X utf8 experiments/shape_probe.py --full
```

Windows, Python 3.13.12. Each search ran once per row in the full
comparison. The shadow also uses a separate untyped recursive helper,
so the measurement covers the complete replacement key. The comparison
does not isolate the contribution of each implementation detail.
It measures neither typed keys nor the full WRITE stage. That first trial
left the production matcher unchanged.

## Production prediction recorded before the change

Keep the existing recursive renderer, including its typed slot lookup.
Move only the joined argument string below the early return for a
relation. Expect the old and new renderers to agree with and without
slot classes, including nested relations and missing slot entries. The
writer hash must change. After substituting that one new provenance
value, expect identical LF-normalized report bytes to those at 6d1615c
and the same full winner digest as above. Expect production search time
at least 20% below the original 80.697939 s in a separate full run.

## Production matcher report

The one-line move in the shared renderer preserves the original slot
lookup, recursive helper and numeric formatting. The production CLI
took 55.520584 s including startup, report writing and captured stdout.
All 27 corpus inputs and 12,777 nodes remained. The shape, typed, family,
aliased and mirror group counts were 1,030, 975, 974, 976 and 5. Parse
problems, slot gaps and ladder violations were all zero.

**Only the writer hash differed.** I compared the new report outside
the repository against the Git blob at 6d1615c. Both writer hashes
matched the corresponding sources. Substituting the new hash for the
single old occurrence made the reports byte-identical after normalizing
CRLF to LF. These are the LF-normalized SHA-256 digests for the run.

| File | Original | Production |
|---|---|---|
| Matcher | `77b7a07ac5248a85b1e787887703f2dcdbb9f08eb99bab652b78c61429474869` | `f0aee75dc1f3c9b2e1aa2c66ddefaf252cde8979382fed5f208f7302f6ded885` |
| Report | `10bbe55754cb28d88863552feeeee0282b676bde06200fe4fad897e82ddf36d2` | `32e02f346012d9f2b88a1de183dadf5df4ee1b1ac33cbca046d5e76d0bb11ef6` |

## Production shape search

The full result digest matched the original
`026eff99bfd374ee84e8d8c203ccd32bda1728f0279f929476b41123ff721e52`.
The same 12,777 trees, 4,186,860 candidates, 2,712 fallback identities
and 3,031 canonical misses were observed. The probe's `original_s`
field always times the checked-out production implementation.

| Production source | Production seconds | Standalone shadow seconds |
|---|---:|---:|
| Before the change, reproducible at 6d1615c | 80.697939 | 44.980709 |
| After moving the join | 49.503578 | 45.197167 |

The new production timing was 38.7% lower than the earlier measurement.
That exceeds the predicted 20%. These were separate runs, each paired
with the same shadow implementation. Machine load and filesystem cache
state were uncontrolled. This timing does not establish a speedup for
the rest of WRITE or for an entire release. No suite or policy change
is inferred.

To reproduce the production comparison, use the revised matcher and
the full probe command above. Run the focused tests again. They now
include a copy of the earlier recursive renderer for differential
checks of typed, untyped, empty and partial slot maps. The seven tests
passed. Use a fresh external file for the CLI report, with `OUT` set
to a directory outside the checkout.

```sh
python -B -X utf8 scripts/match_signatures.py --write-report "$OUT/signature_matches.json"
```

Compare the LF-normalized output to
`git show 6d1615c:reports/signature_matches.json` after checking that
each `provenance.writer_sha256_lf` equals the LF-normalized digest of
its source. Replacing just that old digest with the new one in the Git
blob should reproduce the new bytes.

## What depends on a one-line renderer change?

The live signature ledger, ambiguity measurement and convention probe
were regenerated. Their findings were unchanged. A rerun of the
erratum probe still recorded zero flips on 410 turns and detected its
one planted flip. Three of five environment pins now differ from the
original journals, including the line grammar. The writer now derives
that count from the measured list. Those changes describe the full
interval since the journals, without assigning causality to the renderer.

The matcher pin now has a [dated successor](../experiments/single_pass_relations_prereg.json).
Removing its endpoint or corrupting its digest must still stop replay.
The original parser digest and its chain remain readable.

**A failed trial mattered.** Regenerating two historically sealed files
in place also changed their own hashes. The house-rules checker flagged
three failures, and cold run 2 requires the original registry bytes.
We kept both originals and the checks that bind them. A [separate
rebuild test](../tests/test_render_provenance.py) verifies both seals,
the actual writers and their live reports. It compares the complete
rebuilt data with the old run after accounting for the matcher source
hash in both and the erratum writer hash in the cold registry.

An unmodified rebuild on the original host passed both comparisons
in 3.994 seconds. Portable replay supplies the sealed host dependency
observation, so it does not check another machine's installed software.
It retains the original registry amendment describing the earlier
transition. Every other output field must still match. This distinction
matters for reuse. A different input hash invalidates a previous check
even when a fresh computation proves that the measured values agree.

## Two tests that default discovery skips

Both opt-in transliteration tests initially failed. The delivered
comparison records the relative parent expression from its original run. Today
that expression names a different parent. The registered rate also
records the exact writer, parser, registration and lexicon inputs used
at the time. Recomputing it with current sources changes that metadata.

The [slow tests](../tests/test_transliteration.py) now use temporary
local Git checkouts. The comparison runs at `b1c9440` against
`dfa04f3`. The registered rate runs at `7354188`. Reproduction requires
local Git history and compares both outputs byte for byte with the
original files. The shipped comparison writer must still match the
historical source hash. The working checkout and its branches stay put.

The current rate is also computed and compared in full with a separate
[regression fixture](../experiments/results/transliteration_current.json).
Its registration follows successor pins. For each direct pin the test
checks the exact local registration path before converting that path
to a repository-relative name. No other fields are normalized beyond
line endings. Only provenance and registration metadata differ from
the old rate. All 6,414 newly reached statements still round-trip.

```powershell
$env:COROLLARY_SLOW_TESTS = '1'
python -B -X utf8 -m unittest tests.test_transliteration
```
