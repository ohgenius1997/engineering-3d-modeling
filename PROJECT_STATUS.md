# Project Status

## Memory Metadata
- owner: current-state-index
- read_when: continuing long-running work, before handoff, when AGENTS.md says current state is needed
- update_when: phase, latest conclusion, next step, blocker, risk, or active branch changes
- max_lines: 90
- stale_if: next step is completed, blocker changes, or branch/workstream changes

## Maintenance Rules
- Keep this file short and current-state only.
- Do not store chronological history, debug attempts, or ordinary failures here.
- Put durable rationale in `docs/DECISIONS.md`.
- Put episodic process memory in agentmemory; use `docs/LOG.md` only as a sparse fallback if present.

## Current Snapshot
- Project: Engineering 3D Modeling Skill
- Kind: Codex skill
- Domain: engineering 3D model generation
- Profile: standard
- Dynamic memory: agentmemory
- Current phase: Review preview diagnostic output optimization implemented on `dev-full`
- Current branch: dev-full; merge target: main only when explicitly requested
- Latest conclusion: P1 output-boundary optimization is implemented. Review preview diagnostics keep face normals private for near-coplanar risk detection, while CLI JSON, validation reports, regeneration output, and `validation/current_context.json` use public or compact diagnostic projections with bounded warning/error/sample/pair arrays.
- Next step: commit the P1 output-boundary fix on `dev-full`. Coordinate System Agreement Gate remains implemented on this branch and should be used in real projects.
- Blockers: no functional blocker.
- Active risks: `mobilefan` current read-only sample no longer reproduces the older missing-provenance or semantic-metadata-weakness findings because its current mesh has provenance and zero missing semantic metadata counts; adapter/backend smoke checks are intentionally still opt-in placeholders; strict adapter/backend parameter audits can be slow on imported STEP assemblies; coordinate detection is heuristic rather than a full constraint solver; `experiments/` remains unrelated and should not be touched by this workstream.

## Handoff
- Last completed: implemented `review_preview_diagnostics.public_report`, moved face-normal evidence into a private diagnostic sidecar, switched CLI/summary/validation/regeneration outputs to public or compact reports, and added regression coverage for CLI JSON, current context, validation report, sample bounding, regeneration output, and near-coplanar risk preservation.
- In progress: implementation and validation complete; pending only branch commit for this workstream.
- Validation done: `python3 engineering-3d-modeling/scripts/check_environment.py --json` passed; `python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling` passed; `python3 -m unittest discover -s engineering-3d-modeling/tests` passed unsandboxed after sandboxed run failed only on 127.0.0.1 bind permission; `git diff --check` passed. Read-only dogfood: `mobilefan --format json` emitted no `_face_normals` and reported rendering/broad-control risks; `cdb/power_bank_enclosure --format summary` reported template/provenance limitations and adapter declared.
- Known risks: installed skill copies are not synced and should stay that way unless explicitly requested; mobilefan/cdb are external sample projects and should remain read-only unless explicitly selected as dogfood targets; `docs/coordinate-system-gate-optimization-plan.md` remains an unrelated untracked planning artifact in this worktree.
