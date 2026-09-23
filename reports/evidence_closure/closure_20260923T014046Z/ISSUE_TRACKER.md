# ISSUE_TRACKER — closure_20260923T014046Z

Every issue raised by the prompt or found during execution. Nothing is closed without a
verification artifact.

| # | Issue | Source | Status | Verification |
| --- | --- | --- | --- | --- |
| 1 | Gate T passes on an empty directory (`models_checked=0`, exit 0) | §5, confirmed by execution | closed | `DEFECTS_CONFIRMED.md` V1; `test_closed_loop_validator.py::test_empty_dir_fails` |
| 2 | `executed_source=None` never counted as a disagreement | §5, confirmed | closed | V2; strict comparison, tamper test |
| 3 | Dose mapping never checked (`executed_units=999` accepted) | §5, confirmed | closed | V3; 2,048 dose mappings/model re-derived |
| 4 | Oracle value taken from the artifact under test | §5 | closed | independent DP + enumeration, agree 1e-12 |
| 5 | Coverage driven by the release list, not artifacts | §5 | closed | artifact-driven enumeration; omitted models validated too |
| 6 | Atlas declared "not retained" | §4 | closed | `CLOSED_LOOP_INPUT_RECOVERY.md`; byte-identical, 32/32 worlds |
| 7 | Panel loader turned 5 files into 2 records silently | §6.1, confirmed | closed | V4; `PanelInvalid`, 10 integrity tests |
| 8 | Equal-size but different-identity panels compared | §6.1 | closed | `require_identity_match` |
| 9 | Paired CI treated a single floor realisation as fixed truth | §6.2 | closed | `STATISTICAL_SPECIFICATION.md`; two-stage bootstrap |
| 10 | Crafter floor variance unidentified | research_completion | closed | 5 realisations; within-world sd 0.0135; sign stable |
| 11 | Two analysis paths on different estimators | found in execution | closed | converged; `test_cross_check.py` |
| 12 | Crafter env seed never delivered (`seed=None` → random) | earlier phase | closed | `HA_ENV_SEED_FIX`; patched `crafter.Env.__init__` |
| 13 | `World.nearby()` returns a set → order-dependent dynamics | earlier phase | closed as *documented defect* | limitations paragraph; not fixable in-harness |
| 14 | Fallback RNG drawn from an unbound stream | earlier phase | closed | `FALLBACK_RNG_VERSION` v1/v2, tagged separately |
| 15 | Runs under different flags could pool in one directory | found in execution | closed | every flag tags its directory; Amendment 2 |
| 16 | Floor replicates written into the panel directory | found in execution | closed | quarantined; panel restored; `PUBLIC_PANEL_INTEGRITY.md` |
| 17 | Live-pipeline nondeterminism under greedy decoding | §7 | **open** — `not_identifiable_from_preserved_evidence` | `BLOCKERS.md` #1 |
| 18 | Raw request / batch composition not logged | §7 | `implemented_unverified` | instrumentation added, unexercised at scale |
| 19 | Manuscript claims unmapped to evidence | §9 | closed | `CLAIM_TO_EVIDENCE.md`, `CLAIM_DISPOSITION.md` |
| 20 | Inflation-mechanism inference unsupported | §9 | closed | claim withdrawn from the manuscript |
| 21 | Floor contrast read as causal | §9 | closed | third qualification added |
| 22 | Publication authorization for this run | §10 | **open** | `BLOCKERS.md` #2 |
| 23 | The test suite appends to a committed fixture ledger (`reports/evidence_audit/fixture_demo/RESOURCE_LEDGER.jsonl`) | found in execution | **open, low severity** | `CHANGELOG.md` → Incidental; the test should write to a tmp path, not the repository |
