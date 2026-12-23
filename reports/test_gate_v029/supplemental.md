# Supplemental execution evidence for v0.29.0

These are separate executions of the 63 skips observed during
ordinary discovery on `8adfd36`. No rerun changes a result in
the primary table. The [case index](supplemental.tsv) has one
row per skip with the original reason, execution name and result.
A dash means no further skip reason. Test identifiers here
include the package prefix used by the supplemental invocation.

| Execution | Cases | Passed | Skipped | Seconds |
|---|---:|---:|---:|---:|
| First | 58 | 56 | 2 | 140.611 |
| Late | 3 | 2 | 1 | 259.416 |
| Archives | 2 | 2 | 0 | 1.981 |
| Total | 63 | 60 | 3 | 402.008 |

The first run still lacked the pinned TheAlgorithms files and
retained the full-graph exclusion. The second lacked the tracer
build directory. The third passed the two regeneration tests
with pinned WOLD and OEWN archives available. The times cover
whole invocations. Setup and individual durations are separate.

The build record lists 1,852 copied input files with digests and
a 2.78 s release build of the Rust executor. The executor matched
6,058 cases. On 128 synthetic reader inputs there were no raw or
final mismatches. On 40 synthetic panel inputs there were no raw,
effective or panel mismatches. These are build and synthetic checks.
They do not certify real language performance. No licensed content
is included.

The local check matched the full identifiers in each selection list
to its execution log, required disjoint sets, compared every outcome
and skip reason and verified membership in the primary skips. Each
digest covers the original bytes, including line endings.

| Receipt | SHA-256 |
| --- | --- |
| supp-first.lst | c43f932b2aa8c368332718a7b6dacc6d6b84eb3d412b2c426703e75f8a5a8b62 |
| supp-first.log | 9b113cf0706a7221e56aa5d14b2ba87ebe94658c7e374fcc78cbd014971252d4 |
| supp-late.lst | 5c27ef5eb47783e3a0bf746e86ff4cc6a6e9c5110d9ae6dedd812ec38da1809f |
| supp-late.log | ba0d75598d8baed12d1c3ddacb0bd218934c06114804f386e94d0b3093fe8876 |
| supplement-build.log | 9dd5def063d9c065efacb22ef599d7b2dcce57de6c8ba6cdc655311967545561 |
| supplement-inputs.json | 311ec6a246dc7e9420402fdc93133b98c233c7b5064e115787d12356aa5e0acf |
| supp-archives.lst | 8fac5f605fc410a6fa010390e3cdb55f3e202608db29293e87b7e4aa7e5199ce |
| supp-archives.log | 29440f1aa6b6b55eb550b9ced415919e993ad6ba2619207d247fa1c58189a3f5 |
| supplement-wold.sha256 | 516b2e73467d244911540b3a23a858445c3c14c4f7d270c87c08d2809438faa9 |
