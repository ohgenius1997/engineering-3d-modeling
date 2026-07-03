# Review Preview Diagnostic Output Optimization Plan

## Purpose

The first implementation of review preview guardrails correctly moved unstable
HTML preview failures into a shared diagnostic path. Dogfooding on `mobilefan`
then exposed a P1 output-boundary issue: the diagnostic report keeps internal
face-level normals in the same object that is printed by the CLI and embedded
into `validation/current_context.json` and validation reports.

This plan makes the diagnostic chain lighter and more predictable:

- keep expensive or high-cardinality geometry evidence private to the diagnostic
  algorithm;
- publish only bounded, schema-stable reports;
- store only compact continuation state in project memory;
- use diagnostics as a repair loop input, not as long-term issue history.

## Current Evidence

`mobilefan` confirms that the new guardrails find the right class of problems:

- standard review template is present;
- manifest asset paths are valid;
- mesh shape is mostly loadable;
- provenance is missing or null, so preview trust is `unknown`;
- face semantic metadata is weak for generated reviewable parts;
- broad `scale_axis` controls are risky for an assembly with fixed references;
- overlapping part bounding boxes and transparency create painter-sort risk;
- apparent part interference should be treated as source/layout evidence, not as
  a browser rendering fact.

`cdb/power_bank_enclosure` remains useful as a reference for project-specific
quality:

- dedicated preview mesh generation with stronger semantic face metadata;
- model-specific adapter path for localized preview behavior;
- layout/clearance evidence that explains why the frontend feels trustworthy.

It also proves these strengths should not remain unbounded project freedom:
template drift and missing provenance still need to be surfaced by the standard
guardrail path.

## Output Boundary

The diagnostic helper should maintain three report levels.

1. Internal working state
   - May include face normals, sampled world points, rounded coordinate maps,
     per-edge traversal details, raw part bbox maps, and other derived geometry
     used only while diagnosing.
   - Must not be returned from public APIs, printed by default, or stored in
     project continuation context.

2. Public diagnostic report
   - Used by `scripts/diagnose_review_preview.py --format json` and validation
     report snapshots.
   - Must preserve status, trust, warnings, errors, compact evidence, counts,
     and bounded samples.
   - Must not include private keys such as `_face_normals` or arrays that grow
     with face count unless explicitly capped.

3. Current-context projection
   - Used by `validation/current_context.json` and ordinary continuation flows.
   - Should be smaller than the public diagnostic report.
   - Should communicate the current action boundary: preview trust, primary
     reason, warning/error counts, key gates, and top issue codes.

## Diagnostic Memory Policy

Diagnostics should not become long-term project memory.

- If a diagnostic pass finds no issue, record only the pass conclusion and the
  current trust state.
- If it finds issues, record a bounded current repair state: blocking issue
  codes, counts, top samples, and recommended next repair path.
- Once a repair succeeds, replace the issue state with the new pass summary.
- Do not keep historical lists of resolved preview issues in
  `validation/current_context.json`.
- Durable docs should only keep unresolved blockers, stable decisions, or the
  current next step. Ordinary debug traces belong in transient tool output or
  agent memory.

This matches the desired workflow: diagnose, fix until the issue converges, then
keep the project lightweight.

## Problem Volume Policy

When the diagnostic finds many issues, it should aggregate before storing.

- Cap examples per issue code, for example `max_examples = 5` for current
  context and `max_examples = 20` for public diagnostic JSON.
- Report counts by issue code, part id, and feature id where useful.
- Never enumerate every face, edge, or normal in persistent outputs.
- When counts indicate systemic corruption, recommend a systemic repair instead
  of producing a huge issue list. Examples:
  - restore the standard template;
  - regenerate `review/manifest.json` from authoring truth;
  - rebuild `review/cache/current_mesh.json` with the standard mesh builder;
  - rebuild or disable an adapter that does not return the standard mesh shape.
- Split into batches only when the issue groups are independent and each batch
  has a clear acceptance check.

## P1 Implementation Plan

### 1. Keep face normals private

In `engineering-3d-modeling/scripts/review_preview_diagnostics.py`:

- Stop storing `summary["_face_normals"]` from `mesh_summary`.
- Pass the local `face_normals` list to the rendering-risk calculation, either
  by returning a private sidecar object inside `diagnose` or by changing
  `rendering_risk_summary` to receive `face_normals` as an explicit argument.
- Keep near-coplanar detection behavior unchanged.

Preferred shape:

```python
mesh, mesh_private = mesh_summary(...)
report["mesh"] = mesh
report["rendering_risk"] = rendering_risk_summary(
    manifest,
    report["mesh"],
    report,
    face_normals=mesh_private.get("face_normals", []),
)
```

This makes private diagnostic evidence visible in the call graph without
allowing it to leak into returned JSON.

### 2. Add a public report sanitizer

Add a helper such as:

```python
PRIVATE_REPORT_KEYS = {"_face_normals"}

def public_report(report: dict[str, Any], *, max_examples: int = 20) -> dict[str, Any]:
    ...
```

The helper should:

- recursively remove private keys;
- bound warning/error sample arrays while preserving total counts;
- bound pair/sample arrays such as overlap pairs;
- keep counts and summary fields intact;
- avoid mutating the original report.

`compact_summary` should either call this helper first or share the same private
key stripping logic.

### 3. Make CLI JSON public by default

In `engineering-3d-modeling/scripts/diagnose_review_preview.py`:

- Print `review_preview_diagnostics.public_report(report)` for
  `--format json`.
- Keep summary output as a human-readable bounded view.
- Defer any `--full` raw-diagnostic mode unless there is a proven debugging need.
  The default CLI must stay safe for copy/paste and logs.

### 4. Store compact reports in continuation and validation

In `engineering-3d-modeling/scripts/summarize_model_project.py`:

- Make `review_preview_diagnostic(project)` return the public sanitized report,
  not the raw internal report.
- Prefer storing a compact projection in `review_preview_diagnostic`, or rename
  the stored field later when a schema migration is worth it.
- Keep `review_state.preview` as the primary caller-facing projection.

In `engineering-3d-modeling/scripts/validate_model_project.py`:

- Keep using the full diagnostic internally for gate decisions if needed.
- Store only `public_report(report)` in the returned validation dictionary.
- Preserve top-level validation errors/warnings as strings for compatibility.

In `engineering-3d-modeling/scripts/regenerate_from_review.py`:

- Keep step output based on `compact_summary`.
- Confirm no private diagnostic evidence is written after regeneration refreshes
  current context.

### 5. Add regression coverage

Add tests in `engineering-3d-modeling/tests/test_review_workflow.py` for:

- raw diagnosis can detect near-coplanar rendering risk without exposing
  `_face_normals` in the public report;
- `diagnose_review_preview.py --format json` contains no `_face_normals`;
- `summarize_model_project.py --write-current-context` output contains no
  `_face_normals` and keeps `review_state.preview`;
- `validate_model_project.validate(...)["review_preview"]` contains no
  `_face_normals`;
- warning/error samples are bounded while total counts remain available.

## Follow-Up Guardrails

After P1 is fixed, the next useful standardization work is:

1. Standard preview mesh builder
   - Generate normals, world points, feature ids, part ids, colors, bboxes, and
     provenance consistently.
   - Reduce project-by-project mesh shape drift.

2. Adapter shape smoke check
   - Optional first, because Node execution and parameter perturbation add cost.
   - Verify adapter output has the standard mesh shape and reacts to declared
     adapter-backed parameters.

3. Layout evidence gate
   - Encourage `validation/layout_report.json` for assemblies with fixed
     components, PCBs, batteries, shell splits, or clearances.
   - Diagnose apparent interference as source/layout risk, not only preview
     rendering risk.

4. Template drift repair recommendation
   - Detect exact standard template, recognized legacy template, and drift.
   - Recommend replacing only `review/index.html` from the bundled template when
     drift is the root cause.

## Acceptance Criteria

P1 is complete when:

- `python3 engineering-3d-modeling/scripts/diagnose_review_preview.py <project> --format json`
  prints no `_face_normals` and does not grow linearly with face count through
  internal face arrays;
- `validation/current_context.json` generated by
  `summarize_model_project.py --write-current-context` contains no private
  diagnostic keys or per-face arrays;
- validation reports contain public diagnostic evidence only;
- existing review preview trust behavior is preserved for `unknown`, `warning`,
  `stale`, `invalid`, and `current`;
- `mobilefan` still reports missing provenance, rendering risk, broad assembly
  control risk, and semantic metadata weakness;
- `cdb/power_bank_enclosure` still reports template drift or provenance
  limitations while retaining adapter/semantic mesh positives;
- existing unit tests pass, with the known sandbox exception that tests starting
  a local review server may need unsandboxed execution.

## Implementation Prompt

Use this prompt in the implementation session that already added the review
preview stability guardrails:

```text
Continue in /Users/bytedance/Documents/3d skill on branch dev-full. Do not touch
main, installed skill copies, or external sample projects except for read-only
dogfood commands.

Read AGENTS.md, PROJECT_STATUS.md,
docs/review-preview-diagnostic-output-optimization-plan.md,
engineering-3d-modeling/scripts/review_preview_diagnostics.py,
engineering-3d-modeling/scripts/diagnose_review_preview.py,
engineering-3d-modeling/scripts/summarize_model_project.py,
engineering-3d-modeling/scripts/validate_model_project.py,
engineering-3d-modeling/scripts/regenerate_from_review.py, and the relevant
review preview tests in engineering-3d-modeling/tests/test_review_workflow.py.

Goal: fix the P1 diagnostic output-boundary issue. Internal geometry evidence
such as face normals may be used while diagnosing, but public CLI JSON,
validation reports, and validation/current_context.json must not contain
_face_normals or any unbounded per-face diagnostic arrays.

Implement:
1. Keep face normals private in review_preview_diagnostics.py while preserving
   near-coplanar rendering-risk detection.
2. Add a public_report/report-sanitizer helper that strips private keys and
   bounds warning/error/sample arrays without mutating the raw report.
3. Make diagnose_review_preview.py --format json print the public report.
4. Make summarize_model_project.py and validate_model_project.py store public or
   compact diagnostic reports only.
5. Add regression tests for CLI JSON, current_context, validation report, sample
   bounding, and near-coplanar risk preservation.
6. Update PROJECT_STATUS.md with the new phase, validation, and remaining risks.

Validation:
- python3 engineering-3d-modeling/scripts/check_environment.py --json
- python3 engineering-3d-modeling/scripts/quick_validate.py engineering-3d-modeling
- python3 -m unittest discover -s engineering-3d-modeling/tests
- git diff --check
- Read-only dogfood:
  python3 engineering-3d-modeling/scripts/diagnose_review_preview.py /Users/bytedance/Documents/mobilefan --format json
  python3 engineering-3d-modeling/scripts/diagnose_review_preview.py /Users/bytedance/Documents/cdb/power_bank_enclosure --format summary

Commit the finished work to dev-full only.
```
