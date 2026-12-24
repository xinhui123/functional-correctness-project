# Exploratory analysis of the editable rules

This diagnostic was added during calibration, after seeing ties in Delivery acquisition and the first eight Lift calibration outcomes. It is separate from the [primary test](protocol.md). It must be locked before deployment is released. It has no authority to select a version, revise predictions or promote any change.

The three editable operations have six choices each. Enumerate the 216 configurations, recording how many operations differ from the starting program. At most two edits can reach 91 distinct configurations including the starting rule. Apply each configuration to the same four calibration folds. For each family, save every tie for first place under the implemented precision, the model selected by the existing fixed tie rule, and the precomputed orders of all twelve possible ranking models on every deployment pool.

After the main audit, measure how many different allocations are possible at one, two and four attempts. An allocation is the collection of unordered selections across all eight pools in a family. Report the best success rate and the best mean eligible value available to any single ranker in each set. These two maxima can come from different rankers. Include a bound allowing other choices within first-place ties and a bound allowing any of the twelve rankers. The bounds are retrospective oracle values. They are unsuitable for selecting a production policy from deployment results.

Compare with uniform selection without replacement by averaging over every subset of the given size in each pool. This expectation is an additional reference. The original seeded random order remains unchanged.
