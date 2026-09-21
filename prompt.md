# Receiving-environment verification prompt

> **Current task:** read and execute
> [PROMPT_FINAL_VALIDATION_20260921.md](PROMPT_FINAL_VALIDATION_20260921.md) on branch `zt_0921`.
> It replaces the receiving-only task below when the owner assigns research
> completion. The following instructions are preserved as historical onboarding,
> not a requirement to stop after verification or ask again before authorized work.

## Human operator: before starting

Accept both invitations using your own accounts:

- GitHub repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark
- Hugging Face organization: https://huggingface.co/adaptive-rehab-research

The accounts may use different email addresses. Complete any required login through
official tools; do not paste passwords or tokens into agent chat. Then give the
following instructions to your coding agent.

## Instructions for the coding agent

Repository: https://github.com/ywen0511/adaptive-rehab-agent-benchmark

Your task is receiving-environment verification only, not running the research study.

Clone the private repository, or use the existing checkout if already cloned.
Read these files first, in order:

1. `AGENTS.md`
2. `docs/PRIVATE_RELEASE.md`
3. `README.md`
4. `docs/ORGANIZATION_ACCESS.md`
5. `reports/org_copy_20260912/FINAL_REPORT.md`
6. `docs/ZERO_COST_HANDOFF.md`
7. `docs/RUNTIME_HANDOFF.md`

Then:

1. Inspect the receiving environment and applicable execution limits.
2. Install the locked dependencies in an isolated environment. Do not modify system
   packages or existing environments.
3. Obtain the private inputs using the exact Hugging Face repository IDs and pinned
   revisions specified in `configs/remotes.json`. Do not substitute another revision.
4. Verify the required input hashes.
5. Download, verify, and replay the saved offline fixture using the documented commands.
6. Check replay and metric consistency without generating new real-model responses.
7. Save a local acceptance report in a new, clearly identified directory within the
   checkout. Do not overwrite existing reports.

The report must include:

- Git commit and input revisions used.
- OS, hardware, Python, and dependency environment.
- Commands executed and checks passed or failed.
- Input verification and replay results.
- Any blockers and the exact access or decisions needed.
- Paths to local logs and the acceptance report.
- A proposed next-step plan, without executing that plan.

Hard restrictions:

- No real-model evaluation, GPU jobs, training, paid APIs, purchases, or services that
  could incur additional charges.
- No Git commits, pushes, or uploads of new results.
- Do not bypass execution-policy gates.
- Do not modify frozen references, manifests, or historical results.
- Never put credentials in chat, source files, reports, or logs. Ask the human operator
  to complete login through official tools if authentication is required.
- If private inputs, permissions, or pinned revisions are unavailable, stop the
  affected step and report the blocker. Do not invent inputs or silently substitute
  public or synthetic data.
- If verification requires code changes, report the issue and proposed fix before
  making those changes.

After verification, return the acceptance report and **STOP**. Successful installation
or replay is not authorization to run the full study.

## Human operator: after verification

Send the acceptance report to the project owner. Wait for explicit approval before
asking the agent to execute any proposed next step. Local verification and local logs
are not remote delivery or authorization to start formal experiments.
