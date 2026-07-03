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
- Current phase: Modeling intent clarity guardrail implemented on `dev-full`
- Current branch: dev-full; merge target: main only when explicitly requested
- Latest conclusion: A general modeling intent clarity guardrail is implemented in skill instructions, context routing, validation semantics, scaffolded project `AGENTS.md`, and tests. Agents must clarify geometry-impacting ambiguity or conflicts with authoring truth before editing source or regenerating previews.
- Next step: decide whether to commit, merge, and install this guardrail. The broader `issue_volume` / `repair_recommendation` guardrail for systemic preview failures remains optional future work.
- Blockers: no functional blocker.
- Active risks: `mobilefan` current read-only sample no longer reproduces the older missing-provenance or semantic-metadata-weakness findings because its current mesh has provenance and zero missing semantic metadata counts; adapter/backend smoke checks are intentionally still opt-in placeholders; strict adapter/backend parameter audits can be slow on imported STEP assemblies; coordinate detection is heuristic rather than a full constraint solver; `experiments/` remains unrelated and should not be touched by this workstream.

## Handoff
- Last completed: fixed `review_preview_diagnostics.compact_summary` so warning/error counts use the true counts preserved by `public_report` rather than truncated list lengths; added regression coverage.
- In progress: no active implementation.
- Validation done: `python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling` passed; `python3 -m unittest discover -s engineering-3d-modeling/tests -k scaffold` passed; `python3 engineering-3d-modeling/scripts/check_environment.py --json` passed; sandboxed full unittest failed only on `127.0.0.1` bind permission; the same `python3 -m unittest discover -s engineering-3d-modeling/tests` command passed unsandboxed with 89 tests and 1 skipped; `git diff --check` passed. Previous read-only dogfood: `mobilefan --format json` emitted no `_face_normals` and reported rendering/broad-control risks; `cdb/power_bank_enclosure --format summary` reported template/provenance limitations and adapter declared.
- Known risks: installed skill copies are not synced and should stay that way unless explicitly requested; mobilefan/cdb are external sample projects and should remain read-only unless explicitly selected as dogfood targets.
