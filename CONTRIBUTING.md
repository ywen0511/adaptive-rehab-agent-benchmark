# Contributing

Read `AGENTS.md` and all documents under `docs/` before changing scientific code.

Use a branch per change, keep frozen reference artifacts unchanged, add tests for every
invariant, and report failed gates. A pull request that changes model timing, data splits,
reward, action support, representation content, or primary metrics must identify itself as
a protocol change and must not reuse an existing frozen experiment ID.

Never commit credentials or publish restricted patient-level artifacts without explicit
authorization.
