# CHANGELOG — validation_20260921T232827Z

## Gate Z — release control
- `evidence_audit/gpu_release.py` rewritten (v1 preserved as `gpu_release_v1_superseded.py.txt`).
  `NoChargeAuthority` requires a positive applicable statement; five insufficient substitutes are
  refused by name, including the one the previous gate accepted. Endpoint hosts are **parsed**, not
  prefix-matched. Model revisions must be 40-hex and present in the local cache. Releases bind to a
  job manifest and are re-verified at execution (`verify_at_execution`).
- `evidence_audit/tests/test_gpu_release.py`: 66 tests, all rejection paths, no paid call needed.
- `evidence_audit/request_release.py` rewritten to attest only what we hold. **Result: 4 denied.**

## Gate R — fallback RNG
- `harness_attr/balrog_patch.py`: `_rng` rewritten. Episode identity is stamped at environment
  construction (`_stamp_identity`, patched `make_env`) from the same config object the environment
  reads its seed from. A seeded run reaching a fallback without identity raises
  `MissingEpisodeIdentity`. Streams are versioned (`HA_FALLBACK_RNG_VERSION`, default `v2`).
- `evidence_audit/tests/test_fallback_rng.py`: 11 tests on the real wrapper, including a negative
  control proving `v1` reproduces the legacy collision.
- Job scripts tag result directories with the RNG version so v1 and v2 cannot pool.
- Affected CPU floors re-measured: BabyAI random-valid 0.075 → 0.100; Crafter 0.119 → 0.101.

## Gate D — zero-substitution discrepancy
- `evidence_audit/gate_d_divergence.py` (new): pairs by verified identity, finds the first divergent
  step. Qwen BabyAI 114/160 identical, 46 diverge, **3 at step 0**, 0 substitutions throughout;
  Crafter 0/32 identical, 5 at step 0; Llama BabyAI 27/160 identical.
- Uncertainty now propagates run-to-run variation by resampling nominally identical replicates.

## Gate E — replay and pairing
- `evidence_audit/crafter_replay.py` (new): full-state fingerprints over Crafter's material and
  object maps, player state and counters; five checks across six seeds.
- **Found:** `crafter.Env` is constructed without a seed and draws its world from the global RNG, so
  recorded episode seeds never reached it and conditions never shared worlds. Fixed by injecting the
  configured seed (`_CURRENT_ENV_SEED`); verified identical across separate processes.
- **Found:** Crafter trajectories do not reproduce even when correctly seeded — its dynamics iterate
  identity-hashed sets of objects. Canonicalising `World.nearby` moves first divergence 8 → 28.
  Reported, not worked around.
- `evidence_audit/env_replay.py`: positive tamper control added; detects real corruption 40/40, so
  the expert-probe no-op check now has a demonstrated detector.
- `evidence_audit/paired_analysis.py` rewritten (v1 preserved): 12-factor condition identity;
  expected-episode manifests; duplicates, gaps, corrupt JSON and missing progression reject a
  condition and exit non-zero; unmatched worlds reported on both sides; task-stratified resampling;
  replicate resampling; multiplicity and "includes zero ≠ equivalence" declared.

## Gate M — theory, assets, manuscript
- `sec_method.tex`: identification remark added stating the V*/Q* requirement; the sufficiency claim
  from logs plus a default is withdrawn; authorship accounting separated from causal attribution.
- "Upper bound" / "lower bound" claims for the privileged expert removed in four places.
- Crafter model-versus-floor claims withdrawn from abstract, introduction, results, figure and table.
- Reproducibility claim narrowed to the null policy; live-pipeline nondeterminism quantified.
- Per-task floor table generated from data; the "fails the other two" claim corrected.
- `evidence_audit/paper_assets.py` rewritten: reads the corrected harness, emits
  `ASSET_LINEAGE.json`, and deliberately emits **no** Crafter model macros so a stale reference
  fails the build. Seven stale macros were caught this way during the run.
- `evidence_audit/figures_paired.py`: Crafter panel removed; figure reads the corrected floor.
- `paper2/main.pdf`: 37 pages, 0 errors, 0 undefined citations or references.

## Tests
136 passed / 1 skipped under the analysis interpreter, plus 11 real-wrapper tests under the BALROG
interpreter (pytest installed there this run). New files: `test_fallback_rng.py`,
rewritten `test_gpu_release.py`, updated `test_generated_assets.py`.

## Not done
Gate T (repair-reply and closed-loop raw replay, semantic tamper rejection against raw journals) was
not started. See `BLOCKERS.md` #2.
