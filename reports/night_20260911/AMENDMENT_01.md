# Exploratory follow-up after broad headroom results

The prospective 6,480-case matrix completed without excluded cases, covering 240 distinct
patients and 20 tasks. Coarse-grid gaps grow with horizon; standard/fine-grid gaps remain
small. Many direct-term differences are near zero, suggesting timing of an existing dose
multiset, rather than complex inference, could explain the gap.

Before computing this extra comparison, add **balanced-front**: calculate the ordinary
uniform-budget schedule from known horizon/grid/budget, then sort its doses descending.
This is nonadaptive and needs neither parameters nor future gaps. Compare it on ALL 6,480
saved plans, never selected hard cases. Also compute a privileged uniform-multiset timing
upper bound by sorting doses against the exact persistent coefficients. This latter
diagnostic uses true tau and future gaps and must not be passed off as an ordinary policy.
It separates dose-count choice from ordering. Both preserve the actual M1 reward and D.

Resource extension: <=600 seconds under the same 3,600-second ledger, no new authorization.
Use independent saved-plan convolution and no noise simulations. Save results to a new
night decomposition directory, source run hash, per-case schedules and aggregate tables.
This is exploratory, not part of the preplanned matrix. No extra sophisticated planner
is justified merely by observing a selected gap.

Engineering development incident retained: first supervisor launch encountered a syntax
error plus sandbox denial of `ps`. It was stopped and logged. Fix uses the child's passive
`resource.getrusage` RSS watchdog and parent wall-time supervisor; no elevated permission
or global changes. RSS polling is a best-effort guard, not an OS hard memory sandbox.
