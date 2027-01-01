# What each release could do, and whether it still can

Reviewed 2027-01-01, at v0.32.0. Four readers went through the notes of v0.1.0 to v0.31.0, listed
what a person or a program could ask, and typed the release's own example and one of their own into
the Rust session. What follows marked "checked" was tried a second time by another reader.

128 capabilities. "Rust" is the one session behind `corollary`, `corollary serve` and both APIs.

| Releases | In Rust | Partly | Only in Python | Only data | Weights not on this machine | Never worked, or withdrawn |
|---|---:|---:|---:|---:|---:|---:|
| v0.1 to v0.8 | 6 | 8 | 15 | 5 | 5 | 0 |
| v0.9 to v0.16 | 8 | 6 | 7 | 6 | 0 | 1 |
| v0.17 to v0.24 | 5 | 9 | 9 | 0 | 0 | 0 |
| v0.25 to v0.31 | 16 | 7 | 11 | 3 | 0 | 1 |
| **All** | **35** | **30** | **42** | **14** | **5** | **2** |

One row of the last line is both Python and data, and is counted as data. No trained weights are lost:
the fifteen files behind those five are attached to v0.4.0, v0.5.0 and v0.6.0, and by checksum
no copy is here. The other 1,841 are in the main checkout. v0.30's research models were never published.

`python chat.py` no longer prints the older program's follow-up answers, so "only in Python" mostly
means: in a script nobody would find. `docs/CAPABILITIES.md` said otherwise for scaling edits and
taught words.

## Worth bringing back, best first

| What a person types | What it did | Since | Held by | Work |
|---|---|---|---|---|
| "Which one?" answered with "the circle one" (checked: fails) | narrowed the choice | v0.13 | `scripts/harness.py` | small |
| "What is it a special case of?" (checked: fails) | named the wider law | v0.1 | `reports/specializations.json` | small |
| "Has that been proved?" about a law (checked: fails) | gave its standing and its Lean proof | v0.3 | `verified_by`, `epistemic_status` in `data/` | small |
| "Where did you get that?" after a law (checked: fails) | named file, entry and hash | v0.17 | `serve_chat.py` | small |
| "Actually, make the time 25% longer." | changed the scaling answer, 4/3 to 8/5 | v0.26 | `experiments/dialogue.py` | small |
| "Would that also work for density?" | carried the change to another formula | v0.26 | `experiments/scale_laws.py` | small |
| "Zara says I have 8." beside "I have 5 eggs." (checked: fails) | kept a report apart from a fact | v0.27 | `experiments/dialogue.py` | medium |
| "Call mass heft." (checked: fails) | used your name for a quantity | v0.26 | `experiments/scale_chat.py` | small |
| "Which of my assumptions did you use?" and taking one back | named them, and answered again | v0.21 | `scripts/session_ledger.py` | medium |
| "A glippet is a container that holds twelve marbles." | learned a word and its rule | v0.27 | `experiments/concepts.py` | large |
| "Where does Dotty think Bob is?" | reasoned from who saw what | v0.5 | `scripts/theory_of_mind.py` | medium |
| "Say that formula in words." | spoke it, checked by reading it back | v0.18 | `scripts/realize_term.py` | medium |

The rest was judged low: laboratory demonstrations, internal tools, or things a better part replaced.

## Wrong answers found on the way

Fixed:

- "What is 2^200?" was 400. Whole numbers of any length are now exact.
- "Suppose x is 4." was refuted. The letter is kept, and "what is x plus 1?" is 5.
- "Check a^2+b^2>=2ab for a=3, b=5" was false. So was "2x+1>=0 is the same as x>=-1/2".
- "What if I save $50 instead?" took 50 as the amount wanted.
- After a trade of baskets, both baskets were added together.
- "What colour egg does Alice want?" gave the old colour, because copper was not known as one.
- Knowledge of the world was off in v0.32.0 in any folder that held older trained files beside
  the program, which is every folder that was built in before. Each file is now looked for by itself.

Still open:

- "If p and p implies q, then q" is refuted under one grouping, without asking about the other.
- Twins are stated flatly. Newton's second law and a circle's circumference have one form, and the
  project's own check (v0.15) says that this pair is a coincidence. The answer should say so.
- "Go back" fails in common wordings, and "except Sundays" is not read as a day off.
- "Twice my distance" after a trip doubles the pace.

## The releases

| Release | What it brought | Today |
|---|---|---|
| v0.1 | The same equation across sciences; special cases | first in Rust, special cases not askable |
| v0.2 | Finds such as pH and surprise being one form | in Rust |
| v0.3 | A standing for each claim: proved, guessed, refuted; proofs behind laws | only for claims you type |
| v0.4 | Analogy models that repeat a step | weights on the release page |
| v0.5 | A story world with rules; who believes what; WordNet | words in Rust, beliefs in Python |
| v0.6 | Changing a remembered wish; a model that ranks proof steps | first in Rust, second on the release page |
| v0.7 | A conversation that survives a restart; adding a proved law | Python |
| v0.8 | One typed line for the whole graph; retelling in prose | partly in Rust |
| v0.9 | Reading outside Lean statements | Python |
| v0.10 | A live verifier; programming statements; WOLD words | live checks in Rust, WOLD is data |
| v0.11 | 12,514 ingested statements | data |
| v0.12 | Plain questions find formulas; expressions with values | in Rust |
| v0.13 | Asks "which one?" and takes a short reply | asks, but does not take the reply |
| v0.14 | "Without X" leaves a reading out | Python |
| v0.15 | Flags twins that are coincidence | data |
| v0.16 | "If this is wrong, what else moves?" | withdrawn |
| v0.17 | An OpenAI-style API; a source with each answer | API in Rust, source partly |
| v0.18 | Formulas spoken in checked English | Python |
| v0.19 | Three measurements; reads ≥ and ≤ | in Rust |
| v0.20 | Statements that run; exact big numbers | numbers now in Rust |
| v0.21 | Premises held, named and taken back | held now in Rust, the rest Python |
| v0.22 | Evidence that can be checked alone | partly |
| v0.23 | The API that Codex speaks | in Rust |
| v0.24 | A short turn read by what came before | partly |
| v0.25 | Declaring your own symbol | Python |
| v0.26 | Scaling questions, edited and carried over | asking in Rust, edits Python |
| v0.27 | Trips, recipes, taught words, other people's claims | first two in Rust |
| v0.28 | Faster readers; typed expressions | in Rust |
| v0.29 | Trades between people, as an experiment | never a working skill |
| v0.30 | One session behind chat and both APIs | in Rust |
| v0.31 | Word problems with two readers; lists; rates | in Rust |
| v0.32 | One program; names, library, world knowledge, Lean | in Rust |
