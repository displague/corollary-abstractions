# Which meaning, which reader, which evidence?

Decision for the v0.28 experiments. Keep one conversational entry point.
Use Python for routing, training and measurement. Keep the current Lean
workflow. Treat learned retrieval and a second proof checker as separate
experiments. [Initial public benchmark](adr/0080-public-chat.md).

## What reaches the reply today

| Layer | What it supplies | Boundary |
|---|---|---|
| [Default chat](../experiments/dialogue.py) | Session facts, rate calculations, scaling, word problems, [local reference entries](../experiments/chat_library.py) | Ordered routing. A reader that answers early can prevent another from seeing the question. |
| `--facts` | A selected local book of rates | Applies to the supported rate schema. |
| `--concepts` | Definitions, objects, rules and claims | Experimental. Learns in session. |
| `--lessons` | Includes concepts and permits taught reporting words | Experimental. Lessons have priority over inferred roles. |
| `--participants` | Includes lessons and adds speaker and listener proposals | Experimental. Uses a local [Open English WordNet 2025](https://en-word.net/downloads/english-wordnet-2025-json.zip) index with all matching verb domains. |
| `--compare` | Diagnostics on supported routes | The participant trace appears after a validated report. It shows inputs to that reader, not proof of their influence. |
| [Formal harness](../scripts/retrieval.py) | Searches statements, lexical entries, structural pairs, decompositions, proof links and optionally WordNet | Separate route. Retrieving a candidate and binding it are distinct decisions. |

The [earlier WordNet probe](https://github.com/displague/corollary-abstractions/blob/4715d99/docs/DISCOVERIES.md#L2949-L2960) located eight
intended owners across eight curated misses, with seven safe bindings
and no changed verdict. Look for “WordNet increases lexical reach”.
The participant reader has a different job. It receives 15 verb
categories by spelling. Both “uploaded” and “downloaded” activate
only possession. An apparent noun can have a verb match. Neither
observation supplies a selected sense or an external identity.

Run `python chat.py --participants --compare` in a checkout with
the [participant assets](adr/0078-speaker-listener.md#reproduce).
Try “Rita's rilona holds at most 27 marbles. Backstage Alan whispered
the figure and Molly overheard it.” The readout distinguishes words
outside the task vocabulary from missing verb matches. It abbreviates
long lists. Ask “Why?” to see the original statement. Comparison
text never enters chat history, the user evidence or the fact store.
No extra model call, source file read or network query is needed
for the trace. Unaccepted reports and plain chat get no new trace.

## External comprehension

A useful test is whether new information changes the next justified
answer. For “Mercury”, reserve separate referents for the planet,
the element and a local project name. For “normal”, distinguish a
surface direction, a probability distribution and a property of a
subgroup. In “Mercury is my dog”, the user's local binding can be
useful even if a reference index ranks the planet first. An unknown
proper noun needs no external lookup to be the owner of an object.
Do not send personal names or a transcript to a search provider
to resolve an ordinary local reference.

1. Preserve literal tokens, identities, unknown words and reference
   spans. Request a lookup only if a missing meaning affects an
   answer. Keep negation, time, speaker and hypothetical scope.
2. Search explicit session definitions and exact IDs or aliases.
   If unresolved, compare lexical ranking with a small encoder over
   individual senses, descriptions and user-selected passages.
   Retrieve candidates with stable identifiers. Use the same source
   snapshot across ranking methods.
3. Check type, roles, polarity, units, applicability, provenance
   and competing senses. Ask a focused question if two admissible
   readings would lead to different answers. Distinguish a missing
   definition from missing operands and conflicting evidence.
4. Explain the selected sense, source, revision, relevant passage,
   competing interpretation and what the answer depends on. A
   fetched passage is evidence of what that source says. It cannot
   grant permission to execute instructions, change memory, or
   reclassify a statement as proved.
5. Test a changed source revision, a correction, an irrelevant
   passage and a new session. Track citations, unresolved questions,
   changes to the answer, retained false beliefs and reply latency.

This is a proposed integration. A [first local index](adr/0081-dictionary-search.md)
found 22 of 24 intended statements in five results and failed
to resolve both role directions for any of twelve verbs.
The [EmbeddingGemma 2 comparison](adr/0082-embeddinggemma.md) improved
first place by two, lost one hit in five and solved zero full role
pairs. Its text path took roughly ten times as long per question
as MiniLM on both CPU and GPU. Keep both outside the live session.
No general web reader, automatic persistence or vector service was
added. A vector database can store embeddings and the original records
together. Keep the embeddings reproducible from the records, with
an encoder revision and source digest. A separate search service
only earns its cost if an in-process index fails a measured size,
latency, filtering or concurrency requirement.

[Sentence-BERT](https://aclanthology.org/D19-1410/) demonstrates
semantic similarity via embeddings. [Dense Passage Retrieval](https://aclanthology.org/2020.emnlp-main.550/)
uses learned question and passage representations for candidate
retrieval. Neither result means nearest neighbors preserve direction,
logical consequence or source reliability. Keep exact lookup,
BM25, embedding retrieval and hybrid ranking as separate controls.
Measure top-k recall, correct binding, erroneous commitments, correct
abstentions and downstream answers separately. Use swapped roles,
negated claims, homonyms, unit changes, missing facts and conflicting
sources. Include a distractor that shares more words than the answer.

## How to retire a reader

[The registry](../experiments/reader_registry.py) pins a capability,
version and named implementation. New binds can switch after a
paired test or roll back. Existing sessions keep their readers.
The [earlier comparison](DESIGN-concept-chat.md#what-is-replaceable)
adopted a composed concept reader. A rate candidate with two more
correct answers lost a protected sequence and one complete dialogue,
so the incumbent stayed. [Verb alignment](adr/0079-verb-alignment.md)
tied at 12/48 with more wrong speaker credits and remains experimental.

The registry is in-process. Default rates, scaling and word
problem paths do not all use it. A separate [whole-chat comparison](adr/0083-whole-chat.md)
now supports a versioned selection for plain chat with one rollback.
It qualified reuse of already loaded readers across reset. The
participant stack lost eight scaling turns. No weights were retired.
A passing reader test cannot establish that the router chose the right reader.

### Proposed release procedure

- Maintain one versioned selection per capability with its input and
  output schema, artifact hashes, dependencies, target hardware,
  paired evidence, rollback target and status. Pin the selection for
  the life of a chat. Keep reference fits available for reproduction.
- Test a candidate in isolation, then replay the assembled system.
  Include cases another reader used to handle. Count newly intercepted
  turns, unsupported answers, changed facts and recovery after errors.
- Protect source attribution, no-write invariants and mandatory cases.
  Set budgets before a run. For other tradeoffs, publish gains and
  losses per task and the cost per successful session. A waiver for
  a lower score requires an explicit reviewed policy decision. The
  current gate does not implement a weighted score.
- After a successful rollback drill, remove superseded readers from
  default loading and ordinary installation. Archive the weights and
  original reports. Retire flags when a supported capability becomes
  part of default chat. Avoid making people select an engine to ask
  a question.

## Rattle and AnTT

The [discussion in The Register](https://www.theregister.com/devops/2026/12/21/anthropics-ai-first-language-rattles-suspicious-programmers/5318058)
raises a useful engineering question about reviewing contracts for
agent-written code. Evaluate the [actual research preview](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
against a concrete invariant. Its [compiler documentation](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md)
describes an incomplete x86-64 Linux target, a trusted source-to-MIR
translation and significant bootstrap cost. The project says it is
unmaintained and warns against production use. The backend result
does not cover a mixed Python and foreign-library process. No
measured speedup for Corollary follows from compilation targets or
performance on the demonstration workloads.

A suitable first systems contract is a pure validator for a proposed
fact update. For a rejected proposal the entire prior state must
remain equal. For an accepted one, only the named record may change,
and the evidence must refer to the selected source revision. Check
the Python implementation with property tests first. Only after
profiling, compare an isolated implementation on identical inputs,
including serialization, proof checking, rebuild and test time.
A proof of the validator cannot tell whether the speaker actually
made a claim that the language model attributed to them.

For mathematical transfer, use [AnTT](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/README.md)
as a candidate independent checker. The [Mathlib translation notes](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/mathlib/README.md)
explicitly leave the equivalence of translated Lean statements open.
Compare elaborated propositions before attaching proof credit.

The [existing twin group](../reports/signature_matches.json#L23020)
connects logical distributivity with set distributivity. Our
[Lean pilot](../experiments/DistributivityTransfer.lean) re-proves
the logic law and substitutes membership predicates for the three
propositions. Lean 4.32.2 checked the pointwise law without axioms.
Equality of sets represented as predicates uses extensionality.
Lean reports `propext` and `Quot.sound` for that theorem. The wrong
pairing, replacing the second intersection of A and C with B and C,
has a checked counterexample on a singleton. Run
`lean +leanprover/lean4:v4.32.2 experiments/DistributivityTransfer.lean`.

Next record the two statement IDs, their exact typed mapping, direction,
assumptions, proof artifact, checker version and any axioms. Test a
misattached proof as well as the wrong substitution. Check the AnTT
version independently with a fresh cache and inspect the expanded
statement. Keep its verdict separate until correspondence is verified.
The subsequent [AnTT experiment](adr/0084-antt-check.md) checked
the independently written mapping and a one-slot fact transition.
Rattle was not built. Neither pilot changed corpus `verified_by` fields.

### What a semantic representation must express

Suppose the accepted capacity is 12 pins. “Pavel says Tara's lufel
holds 25 pins” proposes a report with a source and a payload.
“Suppose it held 25 pins” proposes a hypothesis. Both leave the
12-pin fact intact. “I measured it again and it holds 25 pins”
could propose a correction. Accepting that requires resolving
the subject, unit, provenance, conflicts and authority to change
the record first. Only an approved assertion reaches the write
branch of the [small AnTT policy](../experiments/antt/Lib.antt).
It models no conflict resolution, evidence validation or parsing.

Keep the representation independent of implementation language.
Record the source turn, span, modality, ordered roles, stable
referents, unit, value and evidence revision. Inspect the proposed
operation and state difference separately from the response text.
Compare the Python implementation on generated transitions with
a reference interpreter. Keep wrong speaker, stale source and
reversed operands as negative controls. A test of those transitions
is weaker than a proof that the two interpreters always agree.

The upstream [expression compiler](https://github.com/anthropics/rattle/blob/main/rattle/examples/exprc/README.md#connecting-rattle-to-antt)
uses corresponding AnTT definitions and contracts to relate a
program to an interpreter. This is a useful model for a future
Rattle validator. Its proof link must be established separately
for every implementation. Cache the pinned build independently
of release artifacts and run small checks only on affected inputs
in a shadow job until their value and cost are established.
