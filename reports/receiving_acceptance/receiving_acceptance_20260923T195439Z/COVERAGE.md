# COVERAGE — rebuilt by explicit journal/step join

Supersedes `EVIDENCE_COMPLETENESS.md` of run `receiving_acceptance_20260923T104330Z`,
which compared `closed_<condition>` journal labels against `<condition>` step labels as if
they were different conditions and printed `NO` where coverage was complete.

Planned models: **9**. Closed-loop conditions: **5**.
Other journal stages: **dev, fixed**.

| Stage / condition | Journals present | Steps present | Joined complete |
| --- | ---: | ---: | --- |
| closed / `list_enum_uniform` | 9/9 | 9/9 | yes (9/9) |
| closed / `nolist_free_balanced` | 9/9 | 9/9 | yes (9/9) |
| closed / `nolist_free_minimum` | 9/9 | 9/9 | yes (9/9) |
| closed / `nolist_free_random` | 9/9 | 9/9 | yes (9/9) |
| closed / `nolist_free_uniform` | 9/9 | 9/9 | yes (9/9) |
| `dev` (no step trajectories by design) | 9/9 | n/a | yes |
| `fixed` (no step trajectories by design) | 9/9 | n/a | yes |

Rows not jointly complete: **0**

## Status tallies

- journal status: {'present': 63}
- step status: {'present': 45, 'not_applicable': 18}

## Run-level artifacts

- `release`: **present**
- `closed_loop_plan`: **present**
- `fixed_history_plan`: **present**
- `episodes`: **present**
- `priors`: **present**
- `closed_episodes_csv`: **present**
- `fixed_records_csv`: **present**
- `records_json`: **present**
- `followup_release`: **present**
- `followup_selection`: **present**
- `followup_priors`: **present**
- `atlas_episodes_privileged`: **present**
- `atlas_manifest`: **present**
- `atlas_provenance`: **present**
- `atlas_meta`: **present**
- `atlas_summary`: **present**

- Stage-D per-model artifacts missing: **0**; not_applicable (study covers two models by design): **21**

## Public panel

- condition directories: **165**
- with a complete action tape per record: **159**
- directories holding more than one invocation: **8**

## Quarantine

- `quarantine_floor_mistagged`: **present**, 558 files — remains quarantined and excluded from every panel
