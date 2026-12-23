# Partial discovery at 552ce73

This is the failed attempt, kept separately from the publication gate.
The command was `python -m unittest discover -s tests -v` at
`552ce73914ba77615d998c571d13bf2f82a8fd7b`. It ran from
2026-12-22 22:25:26 UTC until 23:39:52 UTC. The launcher recorded
exit 4294967295 after we stopped the already failing run to free
memory for the corrected gate. The original clean checkout and
logs are retained locally. No private paths are included here.

| Stream | Bytes | SHA-256 |
|---|---:|---|
| Standard error | 701,374 | `9eead2384d321da7941070b52425ef819e10a076a3d991c94d4254cf71fb55f4` |
| Standard output | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

Of 4,261 started cases, 4,247 reported success, six reported skips
and seven reported errors. One WRITE case was in flight. The errors
occurred in the historical quotation check and six preregistration
history checks. A history-dependent prerequisite also skipped.
Discovery never reached the summary tracebacks. The seven errors
share a dependency on Git. Only the first error was independently
reproduced in order.

The quotation audit passed in isolation. Running the four noun
checks first reproduced the error. In a child process
`git show 20581cc:README.md` went from exit 0 to exit 128 after
the fixture restored the whole process environment. Git reported
a missing `GIT_CONFIG_VALUE_0`. Windows had dropped an empty value.
In `af95758` only the test's module-level lookup is mocked.
The corrected run started with 23 successful preflight tests,
including both checks in order. Every discovery case and all
seven ledger checks start again from the corrected revision.
No successes from this stream count toward publication.
