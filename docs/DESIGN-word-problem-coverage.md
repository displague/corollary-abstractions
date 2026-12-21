# What language do the math sources contain?

The [Goedel ingestion](../scripts/ingest_goedel_pset.py) and
[sampler](../scripts/sample_goedel_pset.py) read `problem_id` and
`formal_statement`. The original `informal_statement` is still available
upstream. A preliminary scan already found mile and day vocabulary and
duplicate questions. Recovering this text does not establish that a formal
translation is accurate. Many formal statements contain `sorry`.

## Predictions before comparing the two sources

1. A larger share of unique GSM8K questions will mention both a time rate
   and a numeric duration than unique Goedel prompts.
2. Among unique prompts in each source, half expressions will outnumber
   explicit conversational correction cues. Neither source labels an edit
   to an earlier turn.
3. Some GSM8K training questions will recur verbatim in Goedel. Even zero
   exact matches cannot exclude paraphrases or overlap with uninspected sets.

## Method

Read the pinned training shards in [the manifest](../data_sources/manifest.json).
Check bytes, SHA-256 and row counts. Count nonblank UTF-8 question texts and
deduplicate by SHA-256 without case or whitespace normalization. Count each
heuristic once per distinct text as well as once per source row. Test for
cross-source overlap on exact text only. Join the local Goedel sample to
the originals by ID to check recoverability. Exclude solutions, held-out
splits and conversation evaluations.

These are English keyword counts. A rate cue plus a duration can belong
to unrelated actions. Half can refer to an object. A correction cue can
occur inside a quoted story. Conversely, a paraphrase can miss every cue.
This audit measures availability for a later study. It cannot show that
a model binds quantities, learns grammar or tracks a change of mind.

## Results

[Aggregate counts and exact patterns](../experiments/results/word_problem_coverage.json)
cover 1,732,594 Goedel rows and 7,473 GSM8K rows with no blank prompts.
The raw Goedel shards recover a nonblank text for all 2,048 local sample
IDs. Exactly 693,346 Goedel rows repeat a previous prompt. Repeated
prompts might have different formalizations.

| Distinct prompt measure | Goedel | GSM8K main training |
| --- | ---: | ---: |
| All nonblank texts | 1,039,248 | 7,473 |
| Both mile and day vocabulary | 1,131 | 67 |
| Rate and duration | 17,102 (1.65%) | 870 (11.64%) |
| Both plus a half expression | 1,196 | 81 |
| Both plus a correction cue | 65 | 3 |
| Half expression anywhere | 19,622 | 963 |
| Correction cue anywhere | 857 | 12 |

All three predictions held. GSM8K is denser in rate and duration cues
while Goedel offers more candidate texts. A cue such as “actually” says
little about whether a speaker changed a previous request.

**7,146 of 7,473 GSM8K training questions (95.62%) recur verbatim in
Goedel.** Only 327 add a distinct question to this pool. This comparison
concerns two training sources. It says nothing about a test split. Count a
shared question once and retain both provenances. Split by underlying
problem and phrasing family before training. Grouping exact duplicates is
only a first pass. Check formal targets independently and reserve new
multi-turn edits for testing whether a model can update the right quantity.

## Reproduction

With PyArrow and both pinned archives available, run from the repository
root. Set `--goedel-dir` to the directory **containing** `data/` to reuse
an existing cache in place.

```text
python experiments/word_problem_coverage.py --goedel-dir data_sources/archives/goedel-pset --gsm8k-train data_sources/archives/gsm8k/main/train-00000-of-00001.parquet
python -m unittest discover -s tests -p test_word_problem_coverage.py
```

The first command prints JSON. Omit `--gsm8k-train` to audit Goedel alone.
Add `--write` with both inputs to refresh the aggregate. The local run
checked 829,769,155 input bytes and finished in 5.87 seconds. A second run
in 5.76 seconds reproduced the output after newline normalization. No
training or model inference ran. The offline consistency test uses the
standard library. The two fixture tests use synthetic Parquet with PyArrow.
