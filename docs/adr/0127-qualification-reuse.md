# 0127. Reuse Torch outputs only inside one Rust qualification

Status: used for the observer factory and new lexical panels

[0123](0123-reverse-states.md) improved the Rust recurrence. The
[setup measurement](../../experiments/owner_replay/ITEM_COST.md)
still includes running every reference fit twice. Follow the
[paired protocol](../../experiments/owner_replay/QUALIFY.md) to
check whether identical Torch outputs from individual comparisons
can also supply reference majority votes. Limit lifetime to the
current call. Verify weights, actual encoded inputs and voter order.
Keep native scores and decisions independent and preserve the
separate reference API. Never cache a successful qualification.

The [paired measurements](../../experiments/results/qualify_cost.json)
show 362.41 to 240.50 ms for qualification and 616.74 to 491.86 ms
for setup after imports. Launch through the first four-turn session
fell 4.5%. Warm medians stayed at 0.558 ms. All comparisons used
the same six approved fits and 128 saved conversations. The timed
item workload explicitly selects the new path. Its historical loader
still offers the separate calls. No full release speedup is inferred.
