# Replay report (Stage C/D continuation)

Both replays make 0 model calls, run in the GPU worker interpreter (CPython 3.12.14), and work from read-only copies
of the SQLite journals.

- **Stage C, both models** (`stage_c.replay`, inside `stage_c score`): passed. It checks that every journal request equals the
  frozen plan, and that each repair request could be rebuilt from its saved first reply (none needed). It then
  recomputes every scored record, protocol summary and paired contrast from the journal and compares them with the
  saved CSVs (tolerance 1e-12).
- **Stage D, both models** (`stage_d.score`): passed.
  - Each of the 128 LLM trajectories was re-simulated from its seed. Only the saved journal replies were used; the
    step file's actions were not trusted.
  - Record hashes, executed units and outcomes all matched (1e-12).
  - All 2,048 planned replies were present, with none uncertain.
  - Noise agrees across LLM and CPU systems to 6.7e-16.

Replay confirms consistency with the saved responses. It does not mean the GPU would regenerate identical text. The
repeat check (8/8 identical) is observational only.

- **`stage_cx`, both models** (`stage_cx.replay`, inside `stage_cx score`): passed.
  - Every journal request equals the frozen amendment plan.
  - Every repair request (Qwen 154, Llama 392) was rebuilt from its saved first reply and its recomputed validity
    reason, and matched.
  - Scored records, summaries and contrasts (including the Stage C with-list references) were recomputed and
    matched the saved CSVs (1e-12).
