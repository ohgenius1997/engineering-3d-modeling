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
- Current phase: Review preview stability guardrail plan documented on `dev-full`
- Current branch: dev-full; merge target: main only when explicitly requested
- Latest conclusion: mobilefan and cdb review-preview comparisons show the useful fix is a front-loaded lightweight guardrail layer integrated with current-context routing, not only a post-failure diagnostic script. The durable plan is documented in `engineering-3d-modeling/references/review-preview-stability.md`, linked from core review/validation docs, and recorded as a durable decision.
- Next step: implement shared read-only review preview audit helpers, then integrate them into `summarize_model_project.py`, `validate_model_project.py`, `regenerate_from_review.py`, and a future `scripts/diagnose_review_preview.py`. Coordinate System Agreement Gate remains implemented on this branch and should be used in real projects.
- Blockers: no functional blocker.
- Active risks: current review preview validation still accepts missing provenance too easily until implementation lands; strict adapter/backend parameter audits can be slow on imported STEP assemblies; coordinate detection is heuristic rather than a full constraint solver; `experiments/` remains unrelated and should not be touched by this workstream.

## Handoff
- Last completed: added the review preview stability guardrail implementation plan, linked it from `SKILL.md`, `references/review-html.md`, `references/context-routing.md`, and `references/validation.md`, and synced the durable decision/product/workflow/domain docs.
- In progress: documentation-only work; no script implementation started.
- Validation done: `python3 engineering-3d-modeling/scripts/check_environment.py --json` passed; `python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling` passed; `git diff --cached --check` passed. Unit tests were not rerun because this is documentation-only.
- Known risks: installed skill copies are not synced and should stay that way unless explicitly requested; mobilefan/cdb are external sample projects and were inspected read-only; `docs/coordinate-system-gate-optimization-plan.md` remains an unrelated untracked planning artifact in this worktree.
