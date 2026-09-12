# Local checks during private publication

- Official authentication completed for `ywen0511` on both platforms. Token values were
  never printed, copied to the project, or embedded in Git URLs. Official tools manage
  their own login files/keychain outside the project.
  Subsequent GitHub check confirmed `tokenSource=keyring`; Actions run count was zero
  after the initial code push.
- Authenticated API preflight: both HF datasets private, each with only its original
  `.gitattributes`; GitHub private, empty, owner push permission, zero existing workflows.
- Source frozen input verification passed before transfer. The independently retained
  input receipt verifies all 632 downloaded files at its exact remote revision.
- Focused publication/downloader regression: **53 passed in 0.46 seconds**, including
  the new HTTPS dataset-card metadata invariants. JUnit receipt remains locally at
  `.handoff_checks/upload_unit_20260912.xml`; no scientific experiment was run.
- Existing runtime fixture reconstructed successfully: 4 saved fake requests, zero new
  model calls. Ruff passed; 51 Python files are formatted.
- First staging-copy install used a NEW isolated venv based on the available Python
  3.11.8 interpreter; no existing Conda/system environment was modified. Final clean-clone
  acceptance explicitly selects the project's managed Python 3.11.16 interpreter.
- `prepare_delivery.py` portability's null-revision check now tests an in-memory copy
  of configuration. It no longer incorrectly assumes a published registry must be null.
- Readiness reports saved registry state without contacting accounts or using credentials.
  The real-model/GPU/upload guard is not generally unlocked by initial publication.
- The original transfer driver is archived as `TRANSFER_DRIVER.py.txt` for provenance,
  not as an automatically approved reusable uploader. No credentials are inside it.

Additional final regressions and remote clean-clone acceptance are recorded separately
once completed. These checks do not imply Linux, another-computer or real-model acceptance.
