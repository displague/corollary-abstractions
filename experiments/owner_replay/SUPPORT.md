# Can one source support the whole answer?

**Precommitment before inference.** The earlier property and swap
tests are development data. The [new reader](support.py) uses only
frozen training statistics and raw user turns. For each request,
collect rare words it shares with some but not all recent numeric
statements. A useful request needs two such terms. This is a
symbolic control, since these words need not be the actual owner
and item. Do not give the reader the speaker or a list of owners.
Require every identifying term on a single line. Preserve matching
numbers that could not be interpreted as an obstacle to answering.
Keep separate the following outcomes.

* A supported number needs a single matching value and the right
  property. Record literal and source accuracy separately.
* When the references never co-occur, or only the opposite property
  is known, say the requested quantity is missing.
* Two matching amounts for one property require a clarification.
  Do not resolve competing evidence by recency. A claimed conflict
  needs both sources to get evidence credit.
* Return no proposal on uncertain parsing. A generic chat fallback
  does not earn missing or conflict credit.

Compare the sparse and three lexical property heads using the same
intersection. Include a request-blind control that keeps detection
but substitutes terms and property from the last observation,
plain default chat, the old sparse selector and three older hybrids.
Retain results per seed. Use the same strict local GPU model,
instructed to distinguish CONFLICT as well as MISSING, on all
fresh histories. Compare value/action only for that prompt. No
engine receives a test name, answer key or supplied turn type.
Keep socket access disabled.

## Predictions

On the opened swap stories, expect the new sparse reader to
complete at least 12 strict pairs (known number plus explicit
missing), with fewer than five numeric assertions after the swap.
On a new independent set of 24 pairs, expect some supported pairs
in each type (both properties, absent combination, conflict),
more for sparse intersection than old sparse on at least two
types, and more pairs for named third-person stories than first
person after accounting for the different denominators. Expect
at least one lexical fit to outperform sparse intersection on
sourced pairs. A blind control cannot answer both distinct
questions by repeating an answer. Check that prediction rather
than assuming it. No model selection or further tuning on this
set. Report every wrong action, incorrect number, abstention,
setup interruption, warm time and number of fully supported
pairs. Keep 16 retention scripts, including the disputed rate
and both relay orders. These tests cannot authorize deployment.

The independent [author](binding_blind.json) and [key writer](binding_keys.json)
confirmed 24 stories and 48 requests. There are 32 supplied
quantities, eight missing combinations and eight conflicts. Each
group of eight includes two first-person stories. The [driver](binding_trial.py)
pins LF-normalized hashes for both files, applies the same prompt
to each reference input and reads targets after collecting replies.
