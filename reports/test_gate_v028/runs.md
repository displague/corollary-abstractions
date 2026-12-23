# Full discovery for v0.28.0

The clean Windows clone at `af95758cddb836f1e73bc69d7d61af9f08523c2f` ran
`python -m unittest discover -s tests -v` using the project environment.
The process started at 2026-12-22T23:08:19.328875+00:00 and returned at
2026-12-23T02:24:56.919890+00:00. Exit code zero. The checkout remained clean.
The host also ran release checks and research in other directories.
Treat these times as observed wall intervals with concurrent work.

| Tests | Passed | Skipped | Failures | Errors | Seconds in discovery |
|---:|---:|---:|---:|---:|---:|
| 4,362 | 4,357 | 5 | 0 | 0 | 11777.600 |

The [per-module table](outcomes.tsv) records each module once.
For each of its tests, in execution order, append a tab, the
status (`ok` or `skipped`) and a line feed to the full identifier.
The final column hashes those concatenated UTF-8 bytes with
SHA-256. All test identifiers were distinct. The seven ledger
checks in the [release notes](../../docs/RELEASE-v0.28.0.md)
took 417.031 seconds in total, overlapping discovery. No selection
or cached test results replaced discovery. The [earlier failure](initial.md)
overlapped this run for about 32 minutes. Its counts are separate.

| Skipped module and case | Reason |
|---|---|
| `test_algorithms_ingest.Regeneration` | Pinned TheAlgorithms files absent |
| `test_decompose_channels.ChannelSplitOverCorpus` | The full graph check at minimum family size one is disabled for its cost |
| `test_session_run.TraceAttribution` | The ignored tracer build directory was absent |
| `test_transliteration.RegisteredRunRefusalTests` | Historical and current sweeps require Git history and the opt-in slow tests |
| `test_transliteration.ServedDiffTests` | Two historical sweeps require Git history and the opt-in slow tests |

The historical sweep option is `COROLLARY_SLOW_TESTS=1`. No skip
was counted as a pass. The 103 `test_write_stage` outcomes have
the same ordered identifier and status digest as the separate
settings-aware worker at this revision. That comparison alone
does not establish interchangeability of all outputs or failures.

| Local log | Bytes | SHA-256 |
|---|---:|---|
| suite.out | 4,202 | `eb3dd675bb08b6f9bf7c766d25b3f41117830acad01ecfeab77f962eaa2ca142` |
| suite.err | 719,227 | `833ce086a495c895ac06fbef927d3ddfaa5915dd30e3f4c00fa3966f58d9bf6c` |

Only fingerprints are published. The local streams can contain
machine paths and fixture material. The release rotation adds
documentation and verification evidence after the tested revision.
