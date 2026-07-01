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
- Current phase: Review preview stability guardrails implemented on `dev-full`
- Current branch: dev-full; merge target: main only when explicitly requested
- Latest conclusion: the review preview stability plan is now implemented as a shared standard-library read-only diagnostic helper, a read-only CLI, and lightweight gates in summary, validation, and review regeneration. Unknown/stale/invalid preview trust is surfaced in `validation/current_context.json`; invalid preview assets block validation/regeneration success.
- Next step: use the new `scripts/diagnose_review_preview.py` and current-context `review_state.preview` projection in real model-project dogfood, then decide whether adapter/backend smoke checks should be implemented as opt-in follow-up work. Coordinate System Agreement Gate remains implemented on this branch and should be used in real projects.
- Blockers: no functional blocker.
- Active risks: adapter/backend smoke checks are intentionally still opt-in placeholders; strict adapter/backend parameter audits can be slow on imported STEP assemblies; coordinate detection is heuristic rather than a full constraint solver; `experiments/` remains unrelated and should not be touched by this workstream.

## Handoff
- Last completed: implemented `scripts/review_preview_diagnostics.py`, `scripts/diagnose_review_preview.py`, summary/validation/regeneration integration, and unittest coverage for provenance unknown, unsafe manifest paths, invalid indices, coordinate-key closed topology, semantic metadata warnings, part-vs-feature warnings, assembly control warnings, and current-context ready-state gating.
- In progress: implementation complete; pending only branch commit for this workstream.
- Validation done: `python3 engineering-3d-modeling/scripts/check_environment.py --json` passed; `python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling` passed; `python3 -m unittest discover -s engineering-3d-modeling/tests` passed unsandboxed after sandboxed run failed only on 127.0.0.1 bind permission; `git diff --check` passed.
- Known risks: installed skill copies are not synced and should stay that way unless explicitly requested; mobilefan/cdb are external sample projects and should remain read-only unless explicitly selected as dogfood targets; `docs/coordinate-system-gate-optimization-plan.md` remains an unrelated untracked planning artifact in this worktree.
