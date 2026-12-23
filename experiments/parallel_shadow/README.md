# Parallel WRITE shadow experiment

This external research adapter replays all 103 WRITE tests with two independent processes. The ordinary release gate remains required. The runtime is pinned to `591f721e043893a0d9cc7a7b31165debcfd13954`; the native and guarded-validation driver source is pinned to `910801eb357181cfc57529f045126bb7e0c5d5a9`.

Use two existing clean, independent clones of the runtime revision and a read-only driver checkout at the driver revision with the matching native binary already built. Pass the separate driver path explicitly when using this adapter from a later revision. The adapter hashes its own two source files separately from the driver and runtime manifests. It neither creates nor modifies clones. Source and runtime trees must be distinct from the experiment output directory.

Supply three complete retained serial logs with independently recorded SHA-256 pins. They are ordinary forward, native forward and guarded-validation forward with matched cold comparisons for every request. Follow [the serial protocol](../../docs/adr/0170-guarded-validation.md#replaying-the-two-complete-comparisons) to generate these inputs in one independent historical checkout. Preserve its paths and actual build identity across serial runs. Compact result summaries cannot substitute for the complete logs.

## Prepare and paired comparison

Example for PowerShell 7.4 or newer. The variables below identify user-selected existing inputs; the experiment never creates those checkouts. Choose an absent output directory outside every checkout. Use the same fixed Python environment for both children.

```powershell
$runner = (Resolve-Path experiments/parallel_shadow/run_parallel.py).Path
$python = '<path-to-shared-python>'
$source = '<driver-checkout-at-910801e>'
$trees = @('<runtime-clone-a-at-591f721>', '<runtime-clone-b-at-591f721>')
$references = @('<ordinary-forward-json>', '<native-forward-json>', '<guarded-matched-json>')
$referencePins = @('<ordinary-sha256>', '<native-sha256>', '<guarded-matched-sha256>')
$config = '<external-config-json>'
& $python -B -X utf8 $runner prepare --source $source --trees @trees --references @references --reference-sha256 @referencePins > $config
if ($LASTEXITCODE) { throw 'Preparation refused' }
$configPin = (Get-FileHash $config -Algorithm SHA256).Hash.ToLowerInvariant()
$paired = '<fresh-paired-directory>'
& $python -B -X utf8 $runner run $config $configPin $paired --timeout 2400
if ($LASTEXITCODE) { throw 'Paired comparison refused' }
```

The paired default runs 69 actual guarded validations and 69 independent fresh verification requests. Exactly 21 guarded validations use the previously observed trusted-implementation fallback, so the total number of fresh validator subprocess calls is 90. Each fallback has its own output plus independent verifier output. All signatures, original test identities, matcher reports, receipts and profile-call totals must agree with retained references. On Windows each worker has a Job Object for descendant cleanup before the fixture barrier opens. The driver checks separate clones, distinct temporary directories, tracked bytes, the installed validator files, Git executable and the effective Git configuration digests of the runtime clones. It assumes trusted checkouts, startup environment, packages, tools, hooks and machine. These process and directory controls do not create an OS sandbox. Do not run untrusted inputs. POSIX group cleanup has a simulated control only.

The serial log has ordered validator signatures without per-test associations. The standalone two-process pilot supplied the additional per-test distribution and native call pins. Independent caches repeat work, so the expected total is 15,319 native requests versus 7,690 serial. Every new run must match the two workers independently for those pins. Other profiling call totals are checked in aggregate against the serial comparison.

## Optional guarded-only timing experiment

The guarded-only arm is available only after a successful, complete paired arm run using the same pinned adapter, driver and runtime contents. Supply the complete paired directory and its verified comparison SHA-256. The adapter verifies configuration pins, both child receipts, original historical evidence, the summarized comparison, per-test traces, receipt and report evidence, all 69 cold pairs, and profile totals anew. It independently checks the prerequisite in both children before entering the fixture suite. An otherwise successful paired directory made by a different adapter version must be repeated with this version.

```powershell
$pairedPin = (Get-FileHash (Join-Path $paired 'comparison.json') -Algorithm SHA256).Hash.ToLowerInvariant()
$guarded = '<fresh-guarded-directory>'
& $python -B -X utf8 $runner run $config $configPin $guarded --timeout 2400 --guarded-only $paired --paired-comparison-sha256 $pairedPin
if ($LASTEXITCODE) { throw 'Guarded-only comparison refused' }
```

This arm still runs all 103 real tests, 69 validations, 48 internal validations and 21 actual fallback subprocesses, with complete guarded diagnostics per validation. It omits the redundant 69 independent cold runs. Its historical evidence requirements are identical to paired mode, and the per-test validation roster, signatures and raw guarded streams must match the pinned paired run. A missing or changed fallback remains a failed comparison, as does a missing or additional test or receipt. The worker interval covers child launch through exit. A second clock starts before checking the config and ends after comparing evidence. It excludes the separate prepare command, interpreter launch and final summary serialization. CPU seconds, individual peaks and logical I/O describe the immediate children only. The two peaks need not coincide. A timing difference does not establish release readiness or full-suite speedup.

## Verification

```sh
python -B -X utf8 -m unittest discover -s tests -p 'test_parallel_shadow*.py'
```

Synthetic tests cover mutated evidence, missing/extra/shifted fallbacks, incomplete cold results, guarded-only prerequisite refusal, source pins and process containment. The shipped interface is a research adapter; it does not alter the standing serial drivers, release commands or default implementation.
