# Full discovery for v0.29.0

In a separate clean Windows clone at
`8adfd36a391f0f38ec1ce20b295d91e332519735`, the project interpreter ran
`python -m unittest discover -s tests -v`.
The process started at 2026-12-23T14:52:46.732426+00:00 and
returned at 2026-12-23T18:14:53.168453+00:00. Exit 0.
The clone remained clean. The host ran ledger checks
and research concurrently in separate processes.

| Tests | Passed | Skipped | Failures | Errors | Seconds in discovery |
|---:|---:|---:|---:|---:|---:|
| 5,254 | 5,191 | 63 | 0 | 0 | 12104.604 |

All 5,254 case identities were distinct. The
[ordered outcomes](outcomes.tsv) give one row per module
across 417 modules. For each test in execution order, concatenate
its full identifier, a tab, status (`ok` or `skipped`)
and a line feed. Hash those UTF-8 bytes by module with SHA-256.
The 103 WRITE outcomes matched the ordered identity and status
digest of the separate guarded study. That comparison measures
the roster and outcomes only. No accelerated worker, test
selection or saved result replaced any part of discovery.

All 63 skips remain in the main count. The
[supplemental checks](supplemental.md) executed those cases
separately with more inputs and builds available. Sixty passed.
The three remaining exclusions concern pinned algorithm sources,
a disabled exhaustive graph comparison and a tracer build.
See [each reason](supplemental.tsv). The seven
[ledger checks](../../docs/RELEASE-v0.29.0.md#ledger-verification)
took 436.823 seconds in aggregate, overlapping discovery.
The [first attempt](initial.md) contributes no passing results.

| Local log | Bytes | SHA-256 |
|---|---:|---|
| suite.out | 4,202 | `c18c7f9ff3487a84a43457ca8231c5a04f6aec050ac91391acd7bd4cce292e04` |
| suite.err | 852,085 | `39011996df24525c707858fc56aaa137c5c9c9626669e84b3b90af9b63c99438` |

Only the fingerprints and outcome summaries are published.
The original streams can contain machine paths and fixture
material. Commits between the tested revision and tag add
documentation and verification records only.
