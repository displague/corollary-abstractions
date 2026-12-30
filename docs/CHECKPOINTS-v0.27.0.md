# Replaying the v0.27.0 checkpoints

From a fresh checkout of this tag, use Python 3.13 with PyTorch,
NumPy and GitHub CLI. The checks ran with PyTorch 2.13.0 and
PyArrow 25.0.1 on Windows. PyArrow is needed for the word-problem
data. No step below contacts a language model. Downloads are separate
from the offline tests.

## Install only the groups you need

| Archive | Files ending in `.pt` | Bytes in ZIP | SHA-256 of ZIP |
|---|---:|---:|---|
| `corollary-v0.27.0-conversation.zip` | 48 | 3,969,739 | `f3639f86dc72ffe43bda87fd2f14269640b1d697d95fe25811070c0654791336` |
| `corollary-v0.27.0-transfer.zip` | 1,248 | 2,906,531 | `c7ac3f47a5950a91b012b7e05dad0360c18802ed851c5ef5e0f00d95b2f5d762` |
| `corollary-v0.27.0-roles.zip` | 129 | 25,550,725 | `a9ba4a5b24aacc79bb13a1310bdeb52b957a3af2a60d3880314873c059db2f83` |
| `corollary-v0.27.0-adapters.zip` | 27 | 5,747,281 | `9602b032b0d9cde96694b47ce8267d8fb94f16cdebbec8db14ae2c9ff64f4ea0` |

The 1,452 files include controls, separate seeds and exports from
shared fits. In PowerShell, keep the relative paths. Several different
readers have the same filename. Download to a separate directory, then
verify the ZIP hashes against the table before extraction.

```powershell
gh release download v0.27.0 --pattern "*.zip" --dir ../corollary-v027
Get-FileHash ../corollary-v027/corollary-v0.27.0-*.zip -Algorithm SHA256 | Format-List
```

Each archive includes a SHA-256 list for its checkpoints. Extract
into a new checkout to avoid overwriting your own files.

```powershell
Get-ChildItem ../corollary-v027/corollary-v0.27.0-*.zip | ForEach-Object {
    Expand-Archive -LiteralPath $_.FullName -DestinationPath .
    Get-Content -LiteralPath ($_.BaseName + ".sha256") | ForEach-Object {
        $expected, $file = $_ -split '  ', 2
        if ((Get-FileHash -LiteralPath $file -ErrorAction Stop).Hash -ne $expected) {
            throw "Checkpoint mismatch in $file"
        }
    }
}
gh release download v0.26.0 --pattern "*.pt" --dir experiments/results
```

The [nine older files](CHECKPOINTS-v0.26.0.md) still match their
published hashes. Keep them for the previous readers, including the
binder used in the revision comparison. Changes to the surrounding
chat code can change answers independently of the weights.

## Conversation

The archive contains these comparisons. All seed triples in this
section follow the order 11, 23 and 47.

* [Revisions](FOLLOW-UP-RESULTS.md) and [rate grammar](DESIGN-rate-grammar.md).
  The three withdrawal readers found 8, 6 and 8 correct offers
  against nine from the rule on 48 cases. The six rate readers
  compare a recurrent model with a bag of words. The recurrent
  reader got 11–12 of 24 contrast pairs against zero for both controls.
* [Reference](DESIGN-reference-context.md). Twelve files cover
  the basic, varied, window and history conditions. The retained
  comparison reader located 14 of 44 live references fully.
* [Notebook](DESIGN-source-rates.md). Nine files include ordered,
  sorted and support readers. The stricter variant cut unsupported
  calculations from five to one of 20 and finished 10 of 16 dialogues
  versus 11. Chat keeps the earlier reader.

```powershell
python experiments/compare_revisions.py --check
python experiments/compare_rate_grammar.py --check
python experiments/reference_trial.py --check
python experiments/reference_followup.py --check
python experiments/reference_followup.py --discourse --check
python experiments/source_trial.py --check
python experiments/source_trial.py --followup --check
python chat.py --facts examples/rates.json --compare
```

Try “How many eggs for 64 cookies?” followed by “What if I only
have six eggs?” The sample notebook gives 16 eggs then 24 cookies.

The nine [operand](DESIGN-word-problem-pairs.md) files compare
word order, local context and positions for choosing the first
multiplication pair. The full model got 78, 94 and 82 of 181
against 75 each for positions. The nine [quantity](DESIGN-quantity-revision.md)
files compare generated data, mixed data and a separate alignment
model. Correct edits rose from 4, 6 and 8 to 9, 11 and 12 of 24.
The latter proposals also fired on 19 of 24 unrelated turns.

The archive includes the [OpenAI GSM8K MIT notice](https://github.com/openai/grade-school-math/blob/master/LICENSE).
For these three checks, check out v0.30.0 or earlier and fetch the pinned
training data separately. The last two scripts were removed later.

```powershell
python scripts/fetch_sources.py --fetch hf-openai-gsm8k
python experiments/operand_reader.py --check
python experiments/quantity_trial.py --check
python experiments/quantity_followup.py --check
```

## Transfer

Two groups of 624 standalone exports each cover 13 training
conditions, two directions, four label budgets, three seeds and
the source and target models. At zero labeled target rows, paired
observations gave the first three text readers 168, 164 and 163
of 192 against 83, 96 and 99 with shuffled observations. The
[repeat](TRANSFER-RESULTS.md) exposed lost source skills even with
distillation. These checks reload every file and recompute held-out
scores as well as exact accuracy under the stipulated observation model.

```powershell
python experiments/transfer_check.py experiments/results/transfer-v2
python experiments/transfer_check.py --repeat experiments/results/transfer-repeat
```

## Roles and adapters

The 129 files in the roles archive were trained on generated examples.
The groups preserve earlier fits as well as rejected replacements.

| Files | Comparison | Exercise after local setup |
|---:|---|---|
| 6 + 12 | [Ordered versus pooled relationships](DESIGN-conditional-relationships.md) got both directions on six versus zero of 20. [Object readers](DESIGN-object-quantities.md) recovered eight earlier application misses. | `python chat.py --concepts --compare` |
| 33 | [Claims](DESIGN-claims.md), [sources and context](DESIGN-claim-context.md) and [capitalization](DESIGN-speaker-case.md). Paired training fixed twelve missed rules. Seven named reports still became rules in the source trial. | `python experiments/claim_trial.py --check` and `python experiments/claim_case_trial.py --check` |
| 21 | [Introductions](DESIGN-introductions.md), [limits](DESIGN-limits.md) and [focus](DESIGN-focus.md). Both limit readers missed all 24 matched pairs. A span reader recovered two known examples. | `python experiments/intro_trial.py --check` and `python experiments/focus_trial.py --check` |
| 42 | Owners, edits, report scope, verb lessons, stance and gaps. [Teaching a verb](DESIGN-external-verbs.md) worked for 8 of 24 unquoted lessons. The [retention study](DESIGN-stance-transfer.md) found an isolated update retained all 103 earlier completions and gained no new pairs. | `python experiments/lesson_trial.py --check` and `python experiments/stance_transfer.py --check` |
| 15 | [Quantity targets](DESIGN-quantity-target.md) and [repeated labels](DESIGN-repeated-labels.md). Equality within a turn raised raw label accuracy from 0 to 78 of 96. Chat completed zero four-way sets. | `python experiments/target_trial.py --check` and `python experiments/label_trial.py --check` |

The **27 adapters** use generated examples and a separate frozen
English lookup. The six extra label readers got zero exact labels
with English alone and 71 with both signals. The nine [binding readers](DESIGN-label-binding.md)
raised exact direct chats from two to 32–38 of 96, with new false
saves on controls. The six [scope readers](adr/0070-measurement-scope.md)
missed all twelve ordinary capacities in one set. Six new
[qualification readers](adr/0071-qualifier-pairs.md) tested an extra
sentence boundary feature. The selected research panel got 34 of 96
[fixed-length pairs](adr/0072-equal-length-qualifications.md), only 16 in
[both orders](adr/0073-qualifier-order.md). This panel stays experimental.

### Local setup

Twenty-four other files remain local pending redistribution review.
The nine concept files and three transfer versions of the relationship
reader contain a vocabulary built from a [COCA sample](https://www.corpusdata.org/formats.asp).
Twelve person readers used name and adverb pools derived from the
sample. See the [source restrictions](https://www.corpusdata.org/restrictions.asp)
and the [pinned manifest](../data_sources/manifest.json). The 27
adapters omit the vocabulary and external table. Their inputs come
from synthetic texts with a fixed lookup. Loading the lexical readers
checks the local replay file by digest.

If you have authorized local access, put the pinned `corpusdata-coca-wlp`
archive at `data_sources/archives/coca-samples-wlp.zip`. Run from
the repository root with the roles archive installed. The training
scripts refuse to overwrite existing fits. The three replay files
are sufficient for the two chat modes.

```powershell
python experiments/train_concepts.py --device cuda --arms replay
python chat.py --concepts --compare
python chat.py --lessons
```

The [README](../README.md) examples gave one qualifying glippet and
space for seven marbles. After “Brels means thinks” the lesson demo
preserved Milo's five eggs when Zara suggested eight. The three
locally rebuilt replay files matched the original hashes in 15.6
seconds on an RTX 5080 Laptop GPU. Other environments can produce
different bytes. Chat checks reader compatibility. A working chat
alone does not establish a matching research replay.

For the full comparisons install the adapters as well. Rebuild the
person readers for the downstream trials. The target, label, binding,
scope and qualification checks need all earlier dependencies they name.

```powershell
python experiments/train_people.py --device cuda
python experiments/binding_trial.py --check
python experiments/scope_trial.py --check
python experiments/qualifier_trial.py --check
python experiments/qualifier_lengths.py --check
python experiments/qualifier_order.py --check
```

The local person rebuild took 49 seconds, after which all 81
dependencies of the order experiment matched. The order check
then reproduced the committed outputs in 50 seconds. These are
measurements of this setup and exclude a full release verification.

The remaining nine local files support the earlier concept and
relationship comparisons. To fit them after the replay-only step,
run the following. If the hashes differ, report a separate training
run and retain the original evidence.

```powershell
python experiments/train_concepts.py --device cuda --arms scratch english
python experiments/train_relations.py --device cuda --arms transfer
```

All 24 local files matched their original bytes after these rebuilds
on the release machine. The source is [English Corpora](https://www.corpusdata.org/).
A different device or software stack can produce different weights.
