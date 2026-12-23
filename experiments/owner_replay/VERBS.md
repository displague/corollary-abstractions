# Who accepts the replacement number?

[The last test](../../docs/adr/0114-observer-vocabulary.md) found
two failures. A crucial verb was gone before inference. Preserving
the verb was insufficient to know whose opinion it expressed.
Freeze the following test before asking for a new author.

## Design

Give two quantities, then a proposed replacement for one and
two people's judgments of that proposal. Ask about either
quantity in separate conversations. An independent writer supplies
16 stories with four continuations each (all combinations of user
and named person's approval and rejection) and two questions. Keep
the facts and question text identical within a story. Vary the
order of the judgments, where the number occurs, repeated owners,
same or different objects including compounds, limits versus
present counts and target slot. Include pairs where only the
subject of a judgment changes and pairs with an identical suffix.
Use one number per observation and proposal. Exclude the eight
training verb pairs and inflections from the judgment slots.
A new keyer identifies the relevant words, roles and outcome before
seeing outputs. Keep ambiguous readings. No response or key may
inform model selection. Use the existing four-turn protocol with
ordinary Chat, frozen observer and local Qwen, each with its own
replies, the same 192-token reference cap, no extra prompt, no
routing metadata and no retries.

## Prediction before data

Fit three 9,545-parameter readers at seeds 11, 23 and 47 to point
to owner, object head, speaker's verb and other person's verb.
Classify direct observations and reviews of a replacement by
property, with an outside class. Use authored training frames
with invented names, objects and masked predicates plus previously
opened training material. The words at predicted addresses are
available verbatim for dictionary lookup. Use the guarded Rust
vote only after comparing individual and joint decisions with
PyTorch. Keep Python fallback. Fit no new encoder. Freeze the
direction from the eight prior positive and negative verb pairs.
The sign of the dot product on a bare word gives the proposed
polarity. Cache token scores outside the model. Count misses and
cache cost. No lookup by story, phrase list, generation, or
learned arithmetic. A review requires one matching earlier owner,
object and property to replace, preserving its occurrence.

Select the word vote with MiniLM scores in advance. Compare
individual fits, no lexical score, exact identity lookup, character
trigrams, sparse act prediction, shuffled lexical assignments,
the other person's decision instead and a supplied role ceiling.
Report how much information survives the encoding. Check always
keeping, always replacing, following the named person's vote and
following the last predicate on supplied roles. Count full
eight-answer stories, correct changes, untouched and unsupported
changes including silent edits, first acknowledgments, source
links, coverage, confidence by absolute score and blinded readings
of the final words. Keep warm four-turn time, reset, feature
construction and setup separate. Report the two opened writers,
1,750 public replies, 16 scripts, running and allocation probes,
topic changes and unknown or hypothetical revisions separately.

Predict at least 40/64 correct speaker verb addresses, more correct
revisions than identity or absent features and more complete stories
than following the other speaker. Expect at least one unsupported
edit, fewer reviewed answers than Qwen, and median session time
under 5 ms with cached vocabulary. Reject replacement on hidden
harmful edits, lost scripts, new public wrong answers or a missing
provenance check. This synthetic task cannot establish general
language superiority.

## Additional arm after the opened retention test

The frozen candidate at `0d9aa58` has already run. Its opened
retention results fell from 51 to 30 and from 49 to 38. The new
writer's transcripts and key are still sealed, the reference is
running, and the selected candidate and controls remain fixed.
Test one additional, exploratory composition. Give the older
observer the numeric turn only if the new panel selects an
ordinary or outside act and explicitly votes both judgments
absent. A split on a role cannot grant this permission. Keep
the same history. A predicted review must pass the full new
checks. Report old and new unsupported changes including those
made by delegated turns. Expect to recover at least half the
lost correct responses on both older writers, with fewer correct
changes on the new author than the preselected reader. This
comparison cannot select a winner for the original test.

## Diagnosis after opening all results

The preselected reader gave 60 correct answers with 64 unscored.
All 64 speaker verbs immediately follow “I”. Count the success
of that shortcut and locate subject swaps across stories as well
as within them. Quantify the possible gains from identifying
observations and compound nouns. Keep the frozen answers as a
control. In a separate keyed replay, supply the two opening frames,
the proposed change frame, or all three to the same updater.
Also supply just the object heads, or just the assertion and
review decisions including property and absent verb slots.
Keep the dictionary and final question reader fixed. Predict
at least 20 extra correct responses from supplying both initial
facts and fewer than ten from supplying just the change frame.
Report correct source occurrences, strict head agreement and
stale numbers as well as the numeric total. These interventions
are explanatory only and cannot count against another system.
