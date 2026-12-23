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
