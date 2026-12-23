# Partial discovery at 591f721

This is the failed discovery attempt, preserved separately from the
publication gate. The command was `python -m unittest discover -s tests -v`
at `591f721e043893a0d9cc7a7b31165debcfd13954`. It ran from
2026-12-23 14:07:28 UTC until 14:53:26 UTC. The launcher recorded
exit 4294967295 after we deliberately stopped the already failing run
when its successor started. The original clean checkout and logs are
retained locally.

| Stream | Bytes | SHA-256 |
|---|---:|---|
| Standard error | 720,208 | `90b9ce3f5b220aa321d46d80b4686abebe90f2517dc586e4eb2e3c3d4c05b32b` |
| Standard output | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

Of 4,475 started cases, 4,456 reported success, 17 reported skips
and one reported an error. One symbol ledger case was still in flight.
The historical quotation audit failed in discovery. Discovery never
reached the summary traceback. All seven initial ledger commands
separately recorded exit 0.

The historical quotation audit passed in isolation. In a separate Python
process on the initial checkout, `git show 20581cc:README.md` succeeded
before the nine role reproduction tests ran. All nine tests passed, then
the same Git command returned exit 128 with `missing config value
GIT_CONFIG_VALUE_0`. On Windows, the fixture's `patch.dict` restoration
of the process environment drops empty values.

Revision `8adfd36a391f0f38ec1ce20b295d91e332519735` confines that fixture's
mock to the required lookup in the role recipe tests. In the corrected
checkout the nine role reproduction tests passed, followed by the
historical quotation and registry checks in the same process. A fresh
32-case preflight completed with six skips. Discovery and all seven
ledger checks were restarted from the corrected revision. Results from
the initial attempt do not count toward publication.
