# 0188. Can the Rust bridges share the approval mechanics?

## Before refactoring

After the latest fast-forward all four installed approvals in the
main checkout were stale. Expression evaluation selected Python.
Rebuilding and running the existing five qualifications restored
all four approvals in 18.439 seconds including the build, plus a
separate verification process. The build changed the library
image and the source pins correctly prevented stale use.

Consolidate the three repeated approval writers and command-line
handlers in the existing expression bridge. Share the two identical
model-selection paths. Keep the independent model and ABI receipts,
local-only policy, qualification controls, opt-out and fallbacks.
Include the shared helper in the quantity dependency receipt.
Leave owner choice separate. Its failed recheck invalidates an
old receipt and its source is pinned by a historical comparison.

Predict a net reduction of at least 20 active Python lines and no
new files or dependencies. Test the current, missing, stale and
changing cases plus an unsuccessful atomic replacement. Requalify
each enabled arm and compare a fresh cumulative run with all 14
saved semantic fingerprints. Restore the previous tree and rebuild
and requalify for rollback. Neither cached claims nor timing alone
authorize a new component. Preserve every existing release gate.


## What changed

The three bridges now share `publish_qualification` and
`qualification_cli` in [expression_engine](../../experiments/expression_engine.py).
The two model readers also share `select_panel`. A temporary file
is closed before the second source check and the atomic replace.
An injected failure preserved the old bytes, left no temporary file
and did not allow stale execution. The [test](../../tests/test_expression_engine.py)
and 34 other bridge checks passed in 5.233 s, including real builds
for participant and owner choice. This checks the observed windows.
Concurrent source changes after the final check remain possible.

Runtime shrank by 33 Python lines. Ten new test lines give a net
reduction of 23, with no change in file count. The five qualification
commands took 11.558 seconds on the built integration tree. The old
source, staged code and absence of an installed receipt all remain
distinguishable. Existing users of the optional native engines must
[requalify their build](../../experiments/rust_executor/README.md).
For rollback use the three original paths from `b796006`, rebuild
that checkout and qualify its own library. Never copy approvals.

An offline replay of the user's examples produced identical text
in both checkouts. Plain chat conditioned 60 miles on actually
maintaining the pace. Starting at 2,500 miles it got 1,700 with
every third day off, 1,250 after undoing that and halving pace,
then 625 after halving days. It got 16 eggs for 64 cookies. It
still mistook a hypothetical 12-cookie share for a correction,
could not use that share, and declined the conflicting van example.
These are open regression examples. They confer no new capability.


## Cumulative replay

At `a7a27c0` with the four staged bridge and test changes,
`python evaluate.py --json` took 597.960 seconds in ordinary
order. The primary result and all thirteen related semantic
digests matched saved evidence, including the independent
prior assembly, the 22-profile lesson run and the report panel.
Timing is outside those digests. This is a live research replay,
not full release discovery. The subsequent language extraction
has its own differential test against the affected studies.
