# Where is the person judging a claim?

[The previous trial](../../docs/adr/0128-lexical-authority.md)
exposed a short cut. Every training quartet said *I* if the user
judged a statement and *me* if the user heard it. A learner could
ignore the order of the two participants. The selected reader
failed all eight same-bag quartets. Accurate polarity alone did not
fix them. Do not train on any held-out wording or vocabulary.

Before fitting, add 32 independently composed frames with two
grammatical subjects. Balance the order of participants within
property. Exchange their positions and reverse polarity with the
same eight training pairs as before. Randomize names, amounts and
nouns while keeping the training features constant between arms
except for the table intervention. Use all 1,256 examples, fixed
seeds 11, 23 and 47 and the same masked GRU. Compare three panels.

1. Repeat grounded binary training with these extra lessons.
2. Supervise the speaker and predicate addresses on all 64 training
   quartets. Give them a separate judgment class, keeping all other
   binary labels. Only the user may endorse a judgment. Use zero for
   a speaker at the user's address as in the observer study. Query
   the external table at the predicted predicate. Require both
   pointers, an unambiguous vote and a strictly positive score.
   Continue to feed signed features for unknown words.
3. **Select the factored reader without signed token inputs.** Use
   the table only at its predicted address. Compare absent and
   shuffled lookup at inference. Neither the addresses nor the class
   is supplied to Chat. Protect the existing two-judgment revision
   path, prior source checks and visible replies.

Expect the selected model to beat additional examples alone on
the opened 16 quartets, with at least 4/8 correct speaker reversals
on identical bags under supplied direction. Measure predicted
speaker and predicate both separately and together. Report every
earlier writer, hidden write, missing-source error and public change.
The prior test with provided permission is a diagnostic only.

After freezing, use a new author for another 16 stories, half
equal-bag and half case-changing, split equally by property. Keep
the earlier shuffle, script, role and evidence requirements. Count
predicate overlap with both prior tests and training. Include bag,
sparse, previous selected and single-fit controls. Predict at least
6/16 fully supported quartets including two with identical bags,
more than previous and both lookup controls, and more than half
of the 64 statements with both addresses correct. A new
unsupported write blocks replacement. No broad capability or
reference victory claim from this screen.

After the first capture, inspection of the key revealed substantial
verb reuse across authors. Before grading, commission an additional
vocabulary stress test excluding all judgment verbs in both opened
keys and the eight training pairs. Freeze the same methods. Predict
weaker results than on the new sentences with familiar verbs. Count
all missing vocabulary entries and report separate results.
