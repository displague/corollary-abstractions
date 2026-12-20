# What should cross domains?

**Keep identity, vocabulary and arithmetic outside the model.** A
quantity can change names or sensor columns while remaining the same
quantity. The decision about which interpretation a person intended
can still be uncertain. A useful shared core would need to resolve
that uncertainty more reliably or with fewer labels than separate
models and an explicit rule.

The [design and predictions](DESIGN-identity-transfer.md) and
[experiment results](TRANSFER-RESULTS.md) separate three questions.
What survived preprocessing? Can a direct equality check use it? After
that check, is any uncertainty left for learning? The first paired
experiment deliberately introduces noise at a known interface. A model
trained there has no access to raw language or dynamics.

## Lessons from Dynamic Diversity

I checked [the v10 report at 4aab3fd](https://github.com/displague/ai-embedded-dynamic-diversity/blob/4aab3fd0d67c3170591b5f652bcd98c5c0996969/docs/rl-standin.md#L371-L475),
the [training driver](https://github.com/displague/ai-embedded-dynamic-diversity/blob/4aab3fd0d67c3170591b5f652bcd98c5c0996969/scripts/cross_train.py)
and the [component operations](https://github.com/displague/ai-embedded-dynamic-diversity/blob/4aab3fd0d67c3170591b5f652bcd98c5c0996969/src/ai_embedded_dynamic_diversity/rl/cut_back.py).
The numbers below come from that project. No MuJoCo training was run
here. Its cellular world evolved the shared trunk. The body contributed
to selection and trained its own input columns and output rows. It did
not update the winning trunk by gradient descent. The saved body also
needs its input normalization, noise parameters and joint order.
Packing bodies requires the same trunk weights. Matching tensor shapes
alone would allow semantically incompatible combinations.

- A tendon-cloned policy stood 79% versus 27% for a random start in
  the first ten RPO iterations and 77% versus 72% in the last ten.
  This motivates measuring how soon a threshold is reached. In another
  trial the old transfer metric fell from .567 to .435 after body work.
- In a one-seed comparison, moving the trunk freely by 7.2% coincided
  with −.091 and −.045 fitness changes on two world evaluations.
  Anchor strengths 30 and 1000 limited movement to 3.2% and .3%, with
  respective changes of −.039/−.027 and −.013/−.012. Freezing gave
  zero movement and zero change. The body scene counts were 3, 0, 3
  and 2 of six. Less drift alone did not select the best body.
- On paired fresh worlds v10 gained .018 on legacy and .0068 on
  new_env_v1 over v09. Initial body scores were 12 vs 8 of 30 scenes
  and 93 vs 74 of 100 pushes. After 300 further iterations with the
  trunks frozen, those comparisons became 19 vs 15 and 99 vs 98.
  The entire four-scene difference was the 30 N push. A plain cloned
  network reached 22 of 30. Aggregate differences can hide one narrow
  skill. Report results for each held-out family.

These observations motivate testing separate endpoints, freezing,
paired cases and retention. They give no evidence yet that language
improves a controller or that body trajectories improve a chat reader.

## What the papers change about the experiment

**Binding.** [Chen et al.](https://arxiv.org/abs/1902.09006) studied
generalization of role assignments with memory. [Abstractors](https://arxiv.org/abs/2304.00195)
separate relational information from object content. Here an even
smaller control is available. Give references a local lifetime and
test equality before learning an embedding. Permute names and slots
together, then reverse the target only. A representation that cannot
distinguish those interventions deserves investigation before training.

**Evaluation.** [CheckList](https://aclanthology.org/2020.acl-main.442/)
motivates invariance and directional checks. [COGS](https://aclanthology.org/2020.emnlp-main.731/)
and the [compound divergence approach](https://arxiv.org/abs/1912.09713)
motivate withholding compositions. Keep paraphrases, counterpart actions
and duplicate physical paths together. Two withheld factor families and
eight distinct sentences make a development exercise. Next hold out
whole formulas and reference styles, check duplicate structures after
anonymization, and count costs when the system needs to ask again.

**Shared learning.** [HPT](https://arxiv.org/abs/2409.20537) uses separate
input transformations and a shared trunk. [Open X-Embodiment](https://arxiv.org/abs/2310.08864)
shows why diverse paired experience is worth trying in robotics. Our
initial transfer test maps each view into the same binary question by
construction. Keep a pairing-only control and a frozen random trunk.
A benefit from reliable pseudo-labels can exist with entirely separate
weights. Any future test across the two projects needs the same semantics,
a defined action window and an independently observed outcome.

**Forgetting.** [Experience replay](https://arxiv.org/abs/1811.11682)
motivates keeping a small store of prior examples. [Policy distillation](https://arxiv.org/abs/1511.06295)
suggests preserving a distribution of answers. Compare the same buffer
with hard labels and teacher probabilities. [Knowledge insulation](https://arxiv.org/abs/2505.23705)
blocks particular gradients while a separate objective still updates
the backbone. Our selective arm allows only language to update the core.
It tests a restricted version of the idea with no action expert.

**Causality.** [CLEVRER](https://arxiv.org/abs/1910.01442) separates
descriptive and counterfactual questions. [Hindsight instruction grounding](https://arxiv.org/abs/2204.04308)
illustrates learning from an achieved outcome. Keep it in a separate
field from the requested outcome. In this simulation a later sensor
reading can identify a withdrawal. It cannot establish what an observer
knew earlier. The independent [receipt study](DESIGN-corrected-requests.md)
still needs sealed histories and labels before implementation.
