# 0184. What runs between visible test starts?

## Before measuring

[ADR 0179](0179-discovery-intervals.md) attributed about 262 and
252 seconds to intervals starting at the handles census and corpus
analogy. These observations confound adjacent modules. Run each by
itself from the v0.29.0 tree in a fresh process with bytecode writing
disabled. Time import and loading, class setup, individual cases
(including their fixtures), and remaining suite cost. Include process
wall time. Compare the release's ordered ID and outcome hashes.

Predict all 44 outcomes and both digests survive. Expect the analogy
class setup to cost more than ten seconds and its combined cases to
cost more than setup. Expect at least one isolated suite time to fall
outside its observed interval. A concurrent evaluation may affect
timings. Do not change the release gate or extrapolate a speedup.
