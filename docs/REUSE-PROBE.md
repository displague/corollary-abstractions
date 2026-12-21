# Can we reuse one simulated episode report?

## Predictions before measurement

Use the [offline generator](../experiments/paired_episodes.py) at
`8b65686` and its [recorded output](../experiments/results/paired_episodes.json).
Only the bytes from `report()` are eligible. This cannot certify a test
or authorize a release.

I expect every fresh report to match the committed JSON, including the six
view hashes. In five local trials compare an empty store, an immediate
lookup and a forced independent run. Expect five hits and a lower median
wall time on lookup, despite starting a new interpreter and checking the
runtime each time. Time the ordinary uncached command too. These are
process and result cache conditions. The OS file cache is uncontrolled.

Change the generator, the comparison file, the runtime evidence and a
saved result. Require rejection or recomputation in every case. An
undeclared dependency must never get a hit. An unrelated file should
make no difference.

## Observed wall times

**A hit saved about 42 ms against ordinary regeneration.** Filling the
store cost about 27 ms extra. This is a small local saving. The file is
already committed, so reading it directly is sufficient if all you need
is the recorded numbers. The experiment asks whether a verified generation
can supply a second request during the same process.

| Mode | Five trials in ms | Median | Worst |
| --- | --- | ---: | ---: |
| Ordinary script | 146.346, 151.087, 145.184, 146.691, 160.114 | 146.691 | 160.114 |
| Empty store | 177.739, 171.750, 174.080, 185.288, 167.545 | 174.080 | 185.288 |
| Reuse | 102.695, 101.710, 115.971, 104.986, 118.148 | 104.986 | 118.148 |
| Forced regeneration | 167.145, 167.263, 172.291, 170.600, 169.585 | 169.585 | 172.291 |

All five lookups hit. All 15 fresh generations matched the 1,817 bytes
of the recorded report after CRLF normalization. This covers 384 train
and 192 test episodes in three views each. The reference comparison
checks reproduction of the report, including its hashes. It cannot
establish that the simulation or its labels are correct.

These are five trials on Windows, CPython 3.13.12. Each trial starts
with no entry. Empty, reuse and forced run in that order, moving the
ordinary command through the four possible positions. Every timing
includes reading and checking the two project inputs before and after,
interpreter startup, subprocess communication and output validation.
Only the ordinary command omits worker fingerprinting. An earlier
development pass before tightening the worker response check gave
medians of 147.606, 170.352, 102.032 and 172.477 ms in table order.

## What must agree

The [probe](../experiments/reuse_probe.py) keeps one immutable result in
its caller. It has no persistent or shared cache.

- **Project files.** The generator contains its families, physical constants
  and random seed. Its normalized SHA-256 must equal the reviewed pin in
  the probe. Changed code, including a new import, needs fresh review.
  The report is the independent comparison input. The key includes both
  digests, the exact worker program and its flags. Neither file may be
  missing or a symbolic link. In `evaluate`, a change between the two reads aborts.
- **Execution.** Each worker starts with an empty supplied environment
  and `-I -S -B -X utf8`. It receives the approved source via stdin.
  The source runs only on a miss. A Python audit hook rejects file opens,
  imports, directory listings, socket events and subprocess launches
  during generation. Only the parent sees the expected bytes.
- **Runtime.** The worker fingerprints Python version, platform, flags,
  byte order, interpreter files, the Windows Python DLL, module names
  and origins, and the bytes of loaded module files and available
  bytecode caches. Only the digest returns to the caller. A different
  fingerprint forces a fresh report. A hit also requires the saved
  payload to equal the current reference. A failed worker, malformed
  response or fresh discrepancy stops the check.

The [controls](../tests/test_reuse_probe.py) changed the child's actual
optimization flag while keeping the parent request identical. That
forced a fresh, matching report. Corrupting each entry field separately
also forced regeneration. Changing the reference made the fresh check
fail. Changing it during a lookup aborted that lookup. Even an
intentionally misapproved generator attempting an undeclared file read
failed. Synthetic neighbouring docs, reader, weight and writer files
and a shadow `random.py` left the output and hit intact. These files
are irrelevant to this generator only.

Trust the running parent, local interpreter installation and OS. This
probe assumes stable system libraries and ordinary local files. Python
audit events cannot cover arbitrary native code or concurrent replacement
of system files. The result does not support cross-machine reuse, general
test selection, writer shortcuts or a release time estimate. The
[complete gate](RELEASE-SHADOW.md) still applies.

## Reproduce

From the repository root, run the controls and then the stopwatch.

```sh
python -B -m unittest discover -s tests -p test_reuse_probe.py -v
python -B experiments/reuse_probe.py
```
