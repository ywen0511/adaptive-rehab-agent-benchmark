# BLOCKERS

Run `audit_20260920_20260921T022720Z`.

| ID | Item | Status | Reason | Consequence |
| --- | --- | --- | --- | --- |
| I11 | Frequency of the expert fallback's exception path (`except Exception` -> benchmark default) | `not_identifiable_from_available_evidence` | The path was never counted or logged during the original runs; no saved artefact distinguishes a planner failure from a deliberate expert action | A systematic planner failure would appear in the logs as the benchmark default. Recorded in the manuscript limitations; resolving it requires instrumenting the path and re-running, which is new experimental work |
| — | Per-episode seeding and paired condition assignment in the public environments | out of scope for a correction phase | Fixing it requires changing the harness and generating fresh episodes, i.e. new experimental work, and the plan's C3 route is for diagnostics rather than new measurement | All public-environment intervals are reported at the distinct-configuration unit; claims requiring a powered comparison are withdrawn rather than restated. Recorded as the highest-priority next experiment |
| — | ALFWorld, NetHack, MiniHack, BabaIsAI coverage | out of scope | NetHack Learning Environment and the Baba engine do not build on this cluster; ALFWorld is explicitly excluded by the plan | The public arm covers BabyAI and Crafter only; stated in the manuscript |

## Not blocked

Section 5 C3 was **not needed**, not blocked: both candidate diagnostic questions were resolved
from saved artefacts on CPU. See `GPU_DIAGNOSTIC_PLAN.md`. Zero GPU hours, zero live calls, zero cost.
