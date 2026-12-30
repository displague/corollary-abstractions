# 0232. Release checks that resume

December 29, 2026.

A release check took about 2.5 hours in one process. One miss meant starting
again. The goal is 5 to 15 minutes.

## The change

`tests/check.py` splits the suite into parts and runs them side by side. It
records the files each part opened. A later run reuses a pass when none of
those files changed and no file was added or removed. Some parts load a
library built in the repository or start another program, so what they read
cannot be seen. Those parts depend on every file and run again after any
change.

`--clone` tests a private copy of HEAD, so work can go on in the checkout.
`--fresh` reuses nothing. A tag needs one fresh run.

`tests/test_check.py` checks that a pass is reused, that a run resumes after a
miss, that a planted failure is caught, and that a new file ends reuse.

## Measured

One fresh run of all 663 parts, with 7 workers: 662 seconds (11 minutes).
5,416 tests ran, none failed, and 53 were skipped. An earlier run took 923
seconds while a model trained on the same computer.

After one failure, a rerun of the same commit reused 662 parts and took 17
seconds. A change to the code reaches more. 435 of 682 recorded parts start a
program or load a library, so they run again after any change.

The private copy first had no Rust build. The live chat and API tests skipped
themselves there and nobody was told. The copy now builds and qualifies the
session, about 25 seconds, before it tests.

The cold reading was a separate cost of about 57 minutes. It now scrambles
its 200 bundles in eight threads and takes 15.5 minutes. I expected about 8.

## Retired

The parallel shadow runner ([ADR 0176](0176-parallel-staging.md)) ran the 103
WRITE tests in two processes, in about 405 seconds, and never took over the
release check. This does, so the runner and its tests are gone.

## Limits

The full run meets the goal. A release that also needs the cold reading takes
about 27 minutes, which does not. Reuse trusts that a part opens the same
files when they have not changed. A part that depends on the clock, the
network or an outside program can pass from memory when it would fail now.
The fresh run before a tag is there for that.
