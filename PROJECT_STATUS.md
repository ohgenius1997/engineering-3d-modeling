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
- Current phase: Coordinate System Agreement Gate reviewed for main integration
- Current branch: dev-full; merge target: main
- Latest conclusion: Coordinate System Agreement Gate is implemented and reviewed in scaffold, current-context projection, routing, regeneration preflight, review clarity/risk detection, references, and tests. Direction-sensitive assemblies, shell/cutout/airflow/access cases, annotations, and parameter patches now route to `clarify_coordinate_system` or fail regeneration when coordinate aliases are missing or ambiguous.
- Next step: use the merged coordinate gate in real projects; tune heuristic false positives based on observed cases. Do not push or edit `/Users/bytedance/.codex/skills` or `/Users/bytedance/.agents/skills` without explicit user request.
- Blockers: no functional blocker.
- Active risks: coordinate detection is intentionally heuristic rather than a full constraint solver; source-anchor/feature-registry automation remains deferred; `summarize_model_project.py` still owns route planning and may merit extraction only if external intent-aware routing is added later. Full unittest discovery binds a local review server and may need unsandboxed execution in restricted environments.

## Handoff
- Last completed: implemented caller-centered P2 routing/projection/gate-plan support, then tightened high-risk recognition, ready-state semantics, and next-action documentation.
- In progress: implementation complete and reviewed; local main merge requested.
- Validation done: `python3 engineering-3d-modeling/scripts/check_environment.py --json` passed; `python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling` passed; sandboxed `python3 -m unittest discover -s engineering-3d-modeling/tests` failed only on `127.0.0.1` bind permission; the same unittest command passed unsandboxed with 75 tests and 1 skipped; `git diff --check` passed.
- Known risks: `experiments/` remains unrelated and should not be touched by this workstream; installed skill copies are not synced and should stay that way unless explicitly requested.
