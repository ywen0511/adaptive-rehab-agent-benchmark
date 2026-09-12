# Exploratory stronger-baseline check in synthetic worlds

After balanced-front substantially reduced atlas regret, compare the SAME nonadaptive
rule against the posterior planner in all 72 already saved synthetic worlds. This is
an exploratory extension, not an originally planned contrast. Derive balanced-front
regret analytically on the existing plan and subtract the saved posterior regret;
paired additive noise cancels. No new stochastic trajectories, truth-based selection,
candidate tuning or additional model mechanisms. Save the condition-level contrast and
all 72-world/4-seed values. Resource charge is inside the same night summary command.

Engineering configuration hardening: move existing matrix constants to explicit hashed
JSON configs and the unchanged affine synthetic parameter family to a separate JSON.
This must not change scientific outputs; independent-directory bitwise reproduction is
the acceptance gate. Initial output manifests retain their original source hashes; do
not retroactively edit them to pretend they used the later config-file layout.
