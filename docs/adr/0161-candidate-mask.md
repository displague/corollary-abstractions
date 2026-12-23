# 0161. Does a legal owner candidate mask suffice?

## Prediction before measuring

[ADR 0160](0160-owner-failure.md) located eight missing majority
mappings at invalid hold tags and five at disagreement. Across 72
seed readings, 21 raw hold failures selected a name slot that did
not exist in the scanned statement. Before replacing the neural
head, measure the cheapest legal-candidate restriction on the
existing logits. All weights, scan inputs, action scores, existing
action choices, no-link tag, other semantic tags and majority
rule remain fixed. During hold or revise only, exclude unavailable
name slots from the numeric role rows before taking argmax. Keep
the usual decoder and tie guard. The runtime exposes the same
`vote(readers, line, constrained=True)` call as the expanded reader.

Compare an optional unique-owner restriction over the remaining
literal role proposals (maximize total existing logit score,
allow unlimited no-link/other nonowner tags, and abstain on a tied
optimum). All arms keep the frozen reader's earlier token-level
tie refusal, even when one joint assignment would prevail.
This does not require that any candidate receive an
amount. Also compare an explicit no-link alternative: redirect the
maximal unavailable-name logit to the `other` tag using a maximum,
then decode as usual. That preserves the strength of an impossible
proposal as uncertainty about that literal instead of assigning it
to the highest remaining owner. Both controls use the same action,
tag vocabulary and majority as the primary masked arm.

Use all three fixed seeds, the 24 opened matched statements with
both units supplied, and order/proximity controls. Separately inspect
every scannable turn in the earlier 32 opened deferred histories,
supplying the two known units after the opening. Score owner proposals
against the independently labeled facts by turn, value and owner.
Keep wrong and extra owner links, including unknown-answer histories,
non-owner turns and partially right proposals, visible. These are
proposal scores, and a subsequent state guard may reject a proposal.
No new data, weights, labels, tuning, or independent evaluation
are used to construct the inference change.

Predictions:

1. The primary mask will reduce the panel's 18 omissions but retain
   at most one complete matched pair. It will introduce at least one
   wrong full mapping because excluding an unavailable pointer does
   not provide evidence about the remaining candidates.
2. The optional unique constraint will reduce duplicate owner proposals
   and increase at least one seed's complete named mappings, but will
   not exceed the order control's 12 exact mappings at panel level.
3. The explicit no-link alternative will emit fewer bad owner links
   than the primary mask over the earlier 32 histories. The primary
   mask will introduce at least one new bad link on a previously
   omitted or wrong turn in those histories.

All figures concern previously opened material. A successful control
would still need independent contrast and full-assembly retention tests.

## Results

The [mask runtime](../../experiments/role_mask.py) applies a literal-row
constraint to the actual frozen model scores. The [audit](../../experiments/role_mask_audit.py)
replayed the existing 72 seed decisions on the 24 statements and
measured all four arms. All ordinary results agree with ADR 0157.
The [receipt](../../experiments/results/role_mask.json) keeps each
seed's and panel's proposals in both opened sets.

| Control | Seed | Exact / wrong / partial / omitted | Complete pairs /12 |
|---|---|---:|---:|
| Learned | 11 | 4 / 5 / 0 / 15 | 0 |
| Learned | 23 | 3 / 10 / 0 / 11 | 0 |
| Learned | 47 | 6 / 5 / 0 / 13 | 1 |
| Learned | Panel | 4 / 2 / 0 / 18 | 0 |
| Mask | 11 | 8 / 8 / 0 / 8 | 2 |
| Mask | 23 | 3 / 15 / 0 / 6 | 0 |
| Mask | 47 | 13 / 7 / 0 / 4 | 4 |
| Mask | Panel | 8 / 4 / 0 / 12 | 2 |
| Unique | 11 | 11 / 3 / 2 / 8 | 4 |
| Unique | 23 | 6 / 12 / 0 / 6 | 0 |
| Unique | 47 | 16 / 4 / 0 / 4 | 6 |
| Unique | Panel | 12 / 4 / 0 / 8 | 4 |
| Explicit no-link | 11 | 4 / 5 / 7 / 8 | 0 |
| Explicit no-link | 23 | 3 / 10 / 5 / 6 | 0 |
| Explicit no-link | 47 | 6 / 5 / 9 / 4 | 1 |
| Explicit no-link | Panel | 4 / 2 / 5 / 13 | 0 |
| Mention order | — | 12 / 12 / 0 / 0 | 0 |
| Independent nearest | — | 9 / 13 / 2 / 0 | 0 |
| Minimum-distance bijection | — | 10 / 10 / 0 / 4 | 0 |

Prediction 1 was partly refuted. Masking reduced omissions from 18
to 12 and added wrong assignments at cases 6 and 18, but completed
two pairs instead of at most one. The panel's accepted mappings
included three genuine reversals, compared with zero in the frozen
reader. Excluding absent candidates reveals a useful ranked residual
in the existing logits; its reliability still varies widely by seed.

Prediction 2 held. The panel accepted three duplicate-owner mappings
with the primary mask and none with the optional unique constraint.
The latter got 12 exact statements, equal to order, with four complete
pairs compared with order's zero. Across seeds it removed 22 duplicate
owner proposals from the masked set. The unique alternative allows
no-link proposals to win; seed 11 emitted two partial mappings.

The exactness count alone obscures wrong links:

| Panel | Correct links /48 | Bad links | Missed links | Newly bad links |
|---|---:|---:|---:|---:|
| Learned | 9 | 3 | 39 | 0 |
| Mask | 19 | 5 | 29 | 2 |
| Unique | 24 | 8 | 24 | 6 |
| Explicit no-link | 14 | 3 | 34 | 0 |

The explicit no-link arm recovered five partial statements and made
no new bad links here. Unlike the primary mask it cannot use a
lower-scored legal owner to repair an impossible role at that literal.
The unique restriction can select a second-best owner specifically
to avoid a duplicate. Since that alone provides no new linguistic
evidence, a better full mapping count must be weighed against the
additional unsupported proposals.

### Other opened situations

The audit also examined all 128 turns of the earlier 32 histories
from ADR 0155. Opening turns used the ordinary unbound-unit scan;
subsequent turns used the two unit heads from the opening's keys.
Every turn scanned successfully. There were 48 annotated owner
links in 32 turns, and 96 turns with no expected owner observation.
Compare owner and value proposals for hold and revise to the keyed
facts at that turn. This includes unknown-answer cases with a known
observation about a different person. It does not verify a quantity's
unit pointer, successful state write or final numerical answer.

| Arm | Seed | Correct links /48 | Bad links | New bad | False-positive turns with no owner fact | Unknown-history bad links |
|---|---|---:|---:|---:|---:|---:|
| Learned | 11 | 24 | 3 | 0 | 2 | 2 |
| Learned | 23 | 18 | 3 | 0 | 0 | 2 |
| Learned | 47 | 27 | 3 | 0 | 0 | 0 |
| Learned | Panel | 18 | 1 | 0 | 0 | 0 |
| Mask | 11 | 28 | 7 | 4 | 3 | 4 |
| Mask | 23 | 22 | 7 | 4 | 0 | 2 |
| Mask | 47 | 27 | 5 | 2 | 0 | 0 |
| Mask | Panel | 18 | 1 | 0 | 0 | 0 |
| Unique | 11 | 26 | 9 | 6 | 3 | 4 |
| Unique | 23 | 22 | 7 | 4 | 0 | 2 |
| Unique | 47 | 29 | 3 | 2 | 0 | 0 |
| Unique | Panel | 22 | 1 | 0 | 0 | 0 |
| Explicit no-link | 11 | 24 | 6 | 3 | 3 | 3 |
| Explicit no-link | 23 | 20 | 7 | 4 | 0 | 2 |
| Explicit no-link | 47 | 27 | 5 | 2 | 0 | 0 |
| Explicit no-link | Panel | 18 | 1 | 0 | 0 | 0 |

Prediction 3 held in pooled seed counts (18 bad for explicit
no-link versus 19 for masking), but the reduction occurred only in
seed 11; the two other seeds and majority had equal bad counts.
The masked arm introduced four, four and two newly wrong links in
the three individual seeds. The panel introduced none, despite the
new errors in the matched-order statements. In particular, the
masked seed 11 gained bad proposals on case 29, turn 2, one of the
unknown-answer histories. Suppressing nonexistent identities cannot
establish whether an observed quantity is asserted or hypothetical.
The optional unique panel gained four correct links here with no
additional bad links. The individual results still expose adverse
effects that majority agreement can hide.

## Disposition and reproduction

The cheapest control recovers some genuine matched-order reversals,
so keep it as an explicit inference comparator for any later neural
fit. Use the ordinary mask as the primary comparison and retain the
unique and explicit no-link arms as diagnostic alternatives. No new
weights are justified by these opened results alone and none were
created. The relative safety of the primary and optional unique
arms remains to be checked in actual chat on independent statements,
full retention and unknown-answer schedules. No default promotion.

The drop-in `role_mask.vote(readers, line, constrained=True)` has
the same signature as the deferred reader. It imports only the
existing reader, PyTorch and standard-library modules. It never
imports the audit's keys or results. A caller can replace the
experimental `deferred_chat.vote` binding to test it in assembled
chat. `role_mask.vote_mode` exposes the other two controls.

Install the same three expanded checkpoints and EWT training archive
used by ADR 0160, then run `python -B experiments/role_mask_audit.py`
and `python -B -m unittest discover -s tests -p test_role_mask.py`.
The audit blocks network connections and tests exact replay of the
receipt; it performs no training and reads no new independent inputs.
