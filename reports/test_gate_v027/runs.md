# Full discovery for v0.27.0

The clean Windows clone at `c6c4e21273bc64ccd63d10b031e4b068eaac4d96` ran
`python -m unittest discover -s tests -v` using the project environment.
The process started at 2026-12-22T12:00:35.095141+00:00 and returned at
2026-12-22T15:09:39.482736+00:00. Exit code zero. The checkout remained clean.
The host also ran release checks and research in other directories.
Treat these times as observed wall intervals with concurrent work.

| Tests | Passed | Skipped | Failures | Errors | Seconds in discovery |
|---:|---:|---:|---:|---:|---:|
| 4,114 | 4,109 | 5 | 0 | 0 | 11322.094 |

The [per-module table](outcomes.tsv) records each module once.
For each of its tests, in execution order, append a tab, the
status (`ok` or `skipped`) and a line feed to the full identifier.
The final column hashes those concatenated UTF-8 bytes with
SHA-256. All test identifiers were distinct. The seven ledger
checks in the [release notes](../../docs/RELEASE-v0.27.0.md)
took 420.390 seconds in total, overlapping
discovery. No selection or cached test results replaced discovery.

| Local log | Bytes | SHA-256 |
|---|---:|---|
| suite.out | 4,201 | `7aa701ae5d4c3df91789bb52e68419782a5f8160648721ff3354ccbe9275063c` |
| suite.err | 680,532 | `48778b91a6d23c7c5bbed96106811fea44832b38a6ceeecd83973d17186c5aef` |

Only fingerprints are published. The local streams can contain
machine paths and fixture material. The release rotation adds
documentation and verification evidence after the tested revision.

## Five skips

- The Algorithms extraction replay lacked the pinned input files.
- The decomposition check at minimum family size one skips the
  expensive recursive channel on the full graph.
- The trace attribution replay lacked the local tracer build.
- The two historical transliteration sweeps require
  `COROLLARY_SLOW_TESTS=1`. This run used the ordinary environment.

No skipped case is counted as passing. All 103 WRITE staging
tests ran. The launcher interval was 11,344.388 seconds including
interpreter startup, discovery and teardown.
