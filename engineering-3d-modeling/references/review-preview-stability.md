# Review Preview Stability Guardrails

## Purpose

This document turns observed HTML review preview failures into front-loaded,
lightweight guardrails. The goal is to prevent unstable or misleading preview
artifacts before a user opens the review page, while keeping ordinary modeling
loops fast.

Review artifacts remain derived data. A preview is trustworthy only when the
project can prove where it came from, the mesh shape is sane, the manifest
describes the same model, and live preview controls have model-appropriate
behavior.

## Field Evidence

Two project cases motivate the guardrails:

- `mobilefan`: the review HTML matched the bundled template, and the manifest
  paths were valid, but `review/cache/current_mesh.json` had null provenance
  hashes, no parameter snapshot, no face-level `feature_id`, `normal`, or
  `world_point`, opaque per-part colors, broad `scale_axis` preview bindings
  for an assembly with fixed reference components, and source-level layout
  issues that made the fan reference protrude beyond the case envelope.
- `cdb/power_bank_enclosure`: the review HTML had drifted from the current
  bundled template, and the mesh still lacked provenance hashes, but the visible
  preview felt better because the project used a dedicated preview mesh
  generator, semantically grouped faces, `feature_id`/`world_point`/`normal`
  metadata, per-feature colors and edges, a model-specific preview adapter, and
  a layout report for placement and clearance evidence.

The lesson is not to allow arbitrary project-specific review stacks. The useful
parts of `cdb` should become standard helper APIs and validation rules, while
template drift and missing provenance should be blocked or surfaced.

## Trust Policy

Classify review previews with this trust ladder:

- `current`: required files exist, paths are safe, source/parameter/adapter
  freshness hashes match, mesh shape is valid, generated reviewable parts have
  usable semantic metadata, and exposed controls have verified preview behavior.
- `warning`: the preview can be loaded for human inspection, but has limitations
  such as imported reference mesh non-manifold edges, missing optional explicit
  refs, oversized reference groups, or a non-current but recognized template.
- `unknown`: freshness cannot be proved, usually because provenance hashes are
  missing, null, or malformed.
- `stale`: source, parameters, adapter, or other geometry-driving hashes differ
  from the recorded preview provenance.
- `invalid`: manifest paths are unsafe, JSON cannot be parsed, mesh indices are
  invalid, generated-part topology is corrupt, or required live preview adapter
  output is invalid.

Missing recorded hashes must not be treated as `current`. `source_hash`,
`parameters_hash`, and adapter hashes are geometry-driving; missing or changed
values make the preview `unknown` or `stale`. Spec and manifest hash drift may be
metadata-only only when source and parameters still match and no adapter changed.

## Default Lightweight Gate

The default gate should be fast enough to run from
`validate_model_project.py`, `summarize_model_project.py`, and regeneration
workflows. It should avoid importing the backend unless explicitly requested.

Run these checks by default:

1. Template identity:
   - Compare `review/index.html` to the bundled template hash when possible.
   - Report `pass` for an exact match.
   - Report `warn` for recognized legacy templates.
   - Report `fail` for missing HTML or unsafe replacement patterns.
2. Manifest asset routing:
   - Parse `review/manifest.json`.
   - Resolve `preview.mesh_json` and optional `preview.adapter_js` under
     `review/`; reject path traversal.
   - Verify declared current source and STEP paths stay inside the project.
3. Mesh shape:
   - Validate `vertices` as finite 3D points and `faces` as triangle/index
     records.
   - Reject invalid face indices.
   - Count degenerate faces by part and distinguish generated parts from imported
     references.
   - Compute bounding box, face counts, part counts, and feature counts.
4. Mesh topology:
   - Check edge valence by rounded coordinate keys, not raw vertex index pairs.
     Build123d tessellation may duplicate vertices along face boundaries.
   - For `preview.mesh_closed: true`, fail generated parts with boundary edges.
   - Warn, rather than fail, imported reference parts with open or non-manifold
     edges unless the manifest marks them as generated deliverables.
5. Semantic grouping:
   - Verify manifest part ids match mesh `part_id` groups.
   - For single-part projects, warn when multiple `part_id` groups represent
     features instead of separate parts.
   - For assemblies, require generated parts to have stable `part_id` values.
   - Warn when generated reviewable faces lack `feature_id`, `world_point`, or
     `normal`; fail when adapter-backed parameters depend on missing
     `feature_id` groups.
6. Preview provenance:
   - Require provenance hashes for source and parameters.
   - Require adapter path/hash when `preview.adapter_js` exists.
   - Report `unknown` when hashes are missing rather than silently accepting the
     preview as current.
7. Rendering risk:
   - Report a warning for 2D canvas painter-sort risk when an assembly has
     multiple visible parts with overlapping bounding boxes, transparent colors,
     near-coplanar generated surfaces, or large imported reference groups.
   - The warning should explain that this is a preview-rendering limitation, not
     proof of CAD collision.
8. Review control safety:
   - For `scale_axis` and similar broad effects, warn when the project is an
     assembly and fixed reference parts are visible, because the preview may
     scale fixed components in a way the backend does not.
   - Require `preview.effect: "adapter"` for localized holes, cutouts, bosses,
     clips, connector openings, PCB bases, battery clearances, ribs, and other
     topology-sensitive controls.

## Deep Diagnostic Script

Add `scripts/diagnose_review_preview.py` as an explanation tool, not as the only
guardrail. It should reuse the same helper functions as the lightweight gate and
produce a structured report:

```json
{
  "schema": "engineering-3d-modeling.review_preview_diagnostic.v1",
  "status": "warn",
  "trust": {"preview": "unknown", "reason": "missing source_hash"},
  "checks": [],
  "warnings": [],
  "errors": [],
  "template": {},
  "manifest": {},
  "mesh": {},
  "provenance": {},
  "rendering_risk": {},
  "assembly_overlap_risk": {},
  "adapter": {}
}
```

The script should be read-only by default. It may provide optional switches for
heavier checks:

- `--adapter-smoke`: execute `preview.adapter_js` in Node and verify standard
  mesh output plus parameter reactivity.
- `--backend-smoke`: import `source/model.py` and perturb backend geometry
  signatures. This is expected to be slower and should not run by default.
- `--format summary|json`: emit either a human summary or machine-readable JSON.

Expected mobilefan findings:

- template exact match;
- manifest paths valid;
- mesh shape mostly valid;
- provenance hashes missing or null;
- mesh parameter snapshot empty;
- all faces missing `feature_id`, `normal`, and `world_point`;
- assembly `scale_axis` controls may scale fixed references incorrectly;
- source/model layout issue causes fan reference to exceed the case envelope;
- rendering risk due to assembly overlap and painter-sort limitations.

Expected cdb findings:

- template drift from the current bundled template;
- adapter declared and reachable;
- mesh face metadata is strong for generated reviewable parts;
- provenance hashes missing;
- imported `pcb_reference` has non-manifold/open edges and skipped faces;
- generated-part preview quality is acceptable despite imported-reference mesh
  warnings.

## Standard Preview Mesh Builder

Introduce a reusable helper, either as `scripts/review_preview_utils.py` or as
generated source scaffolding, so project authors do not hand-roll preview mesh
shape differently in every project.

The builder should produce faces shaped like:

```json
{
  "indices": [0, 1, 2],
  "part_id": "body_shell",
  "feature_id": "usb_c_cutout",
  "world_point": [36.2, 0.0, 30.2],
  "normal": [1, 0, 0],
  "color": "rgba(40, 95, 155, .30)",
  "edge": "rgba(35, 45, 60, .38)"
}
```

Default behavior:

- Deduplicate vertices by rounded coordinates to make coordinate-edge topology
  checks meaningful.
- Compute `world_point` and `normal` for every non-degenerate face.
- Preserve declared `part_id` and `feature_id` from the call site.
- Use a standard assembly color palette:
  - generated enclosure/body parts: muted translucent blue/teal;
  - generated functional features such as bosses or mounts: warmer accent;
  - fixed/reference parts: neutral gray or low-saturation green;
  - imported reference meshes: lower opacity and lower-priority edge emphasis.
- Record mesh provenance:
  - `source_hash`,
  - `parameters_hash`,
  - `spec_hash`,
  - `manifest_hash`,
  - optional `adapter_path` and `adapter_hash`,
  - optional input file hashes for imported references.
- Record parameter snapshot values only for parameters that affect preview or
  are exposed in the manifest.

## Adapter Policy

Use model-specific adapters when the browser preview needs to change localized
or topology-sensitive features without rebuilding CAD immediately. Adapter
configuration must be generated from authoring truth or validation evidence, not
invented by hand in the manifest.

Adapter-backed controls are appropriate for:

- hole diameter or placement in a known feature group;
- connector cutout length/width;
- lid opening dimensions;
- rib, boss, slot, or mount dimensions;
- formula-driven profiles and guide vane counts.

Adapter-backed controls must:

- use `preview.effect: "adapter"`;
- declare `manifest.preview.adapter_js`;
- keep `adapter_config` limited to baseline constants, sampled reference points,
  tolerances, and non-editable model settings;
- return standard review mesh shape;
- keep saved parameter patches as review data until backend regeneration passes;
- be verified by lightweight adapter shape checks and parameter reactivity checks
  for every exposed adapter-backed control;
- for parameters that declare `validation.affects_geometry: true`, pass both
  backend geometry perturbation and adapter preview perturbation so formula drift
  cannot hide behind a working backend source or a merely present adapter file;
- preserve simple spec parameter constraints across the exposed slider ranges, or
  keep the unsafe parameter backend-only until the backend regeneration workflow
  can validate the coupled values.

Avoid assembly-wide `scale_axis` for projects with fixed reference components
unless the manifest explicitly declares `preview.scope`, `preview.feature_refs`,
or `preview.rationale` explaining why the approximation is safe.

## Assembly Layout Evidence

Assembly projects should generate a lightweight layout report when they contain
fixed components, imported CAD, batteries, PCBs, shell splits, airflow/access
directions, or mounting constraints.

Recommended file:

```text
validation/layout_report.json
```

Minimum contents:

- overall envelope;
- generated-part bounding boxes;
- fixed/reference component bounding boxes;
- placements and transforms for imported components;
- intentional containment relationships;
- clearance targets and measured values;
- collision/interference findings with severity and rationale;
- coordinates used by preview adapters.

The preview diagnostic should use this report when present to distinguish:

- intentional containment, such as a battery reference inside a shell;
- expected contact or locating features, such as a lid rib in a body groove;
- true interference or violated clearance;
- broad bounding-box overlap that needs exact CAD validation.

## Current Context And Routing Integration

The lightweight gate should feed the existing caller control plane rather than
become a separate workflow island.

`scripts/summarize_model_project.py` should project review preview state into:

- `trust.review_preview`: `current`, `warning`, `unknown`, `stale`, or
  `invalid`;
- `review_state.preview`: mesh path, provenance status, template status,
  semantic metadata summary, adapter status, and rendering-risk summary;
- `ready_states.review_preview_ready`: true only when preview trust is current
  or an explicitly acceptable warning;
- `ready_states.draft_review_ready`: false when the authoring truth exists but
  preview trust is unknown, stale, or invalid;
- `routing.recommended_tags`: include `review_preview_stability` when preview
  trust needs inspection or repair;
- `gate_plan.required`: include `review_preview_stability` for preview-changing
  work and for regeneration that rewrites `review/cache/current_mesh.json`;
- `gate_plan.optional`: include `diagnose_review_preview` when a human-readable
  explanation would help but the lightweight gate already identified the class
  of issue.

This keeps the common route light: an agent can read current context and know
whether the preview is safe to show, stale, unknown, or invalid before opening
large project files.

If the user reports frontend symptoms such as changing triangle colors during
rotation, incorrect part coloring in perspective view, or apparent overlap, the
route should first classify them:

- color changes during rotation: likely rendering-risk or missing semantic edge
  metadata unless mesh topology proves invalid;
- part colors not displaying correctly: likely manifest/mesh `part_id`, color,
  transparency, or painter-sort issue;
- apparent interference: possible physical assembly issue only after layout or
  collision evidence confirms it.

Do not let these symptoms skip CAD validation. The preview gate separates
frontend rendering risk from source/model or assembly-layout defects so the
repair lands in the right artifact.

## Implementation Plan

### Phase 1: Documentation And Fast Guardrail Design

- Add this document and route it from `SKILL.md`, `references/review-html.md`,
  and `references/validation.md`.
- Define the diagnostic report schema in prose before adding scripts.
- Update the HTML review guidance to treat semantic mesh metadata and preview
  provenance as part of the review contract.

Acceptance:

- The docs identify mobilefan and cdb failure/success patterns.
- The docs distinguish lightweight default gates from deep diagnostics.
- The docs define clear pass/warn/fail behavior.

### Phase 2: Shared Read-Only Audit Helpers

- Add a helper module for:
  - safe review asset path resolution;
  - template hash comparison;
  - mesh normalization;
  - coordinate-key edge topology;
  - part/feature/metadata summaries;
  - provenance status classification;
  - rendering-risk summaries;
  - assembly bbox overlap summaries.
- Keep helpers standard-library only.

Acceptance:

- Helpers can inspect mobilefan and cdb without importing build123d.
- `mobilefan` reports missing provenance and semantic mesh warnings.
- `cdb` reports template drift and imported reference mesh warnings without
  failing generated reviewable parts.

### Phase 3: Lightweight Gate Integration

- Integrate the helper into:
  - `summarize_model_project.py`, so `validation/current_context.json` no
    longer marks null provenance as `current`;
  - `validate_model_project.py`, so preview mesh and semantic issues appear in
    ordinary validation;
  - `regenerate_from_review.py`, so successful regeneration cannot leave a
    preview with invalid or unknown freshness when the preview changed.
- Add a true read-only mode or avoid hidden writes during validation routes that
  are meant for diagnostics.

Acceptance:

- Null `source_hash` or `parameters_hash` yields `preview.status: "unknown"` or
  a validation warning/failure based on command strictness.
- Invalid manifest asset paths fail.
- Missing generated-part feature metadata warns.
- Standard template match passes; recognized legacy template warns.

### Phase 4: Diagnostic Script

- Add `scripts/diagnose_review_preview.py`.
- Reuse shared helpers.
- Add summary and JSON output.
- Keep backend and adapter execution optional.

Acceptance:

- `python3 engineering-3d-modeling/scripts/diagnose_review_preview.py /path/to/project`
  performs no writes.
- It explains mobilefan's provenance, semantic mesh, scale-axis, bbox, and
  rendering risks.
- It explains cdb's strong semantic mesh/adapter pattern while flagging template
  drift and imported reference topology issues.

### Phase 5: Preview Mesh Builder And Scaffolding

- Add a standard preview mesh builder helper.
- Update `init_model_project.py` scaffolding to produce or reference the helper.
- Update source generation guidance so projects prefer dedicated
  `source/generate_preview_mesh.py` for complex assemblies.
- Ensure generated mesh provenance includes all authoring truth hashes.

Acceptance:

- New scaffolded assembly projects can generate review mesh with semantic face
  metadata without bespoke boilerplate.
- The generated mesh passes the lightweight preview guardrail.
- Imported references can be marked as reference groups so non-manifold warnings
  do not incorrectly block generated CAD.

### Phase 6: Adapter And Layout Evidence Standards

- Add a documented adapter scaffold pattern.
- Add optional layout report schema examples for assemblies.
- Extend `audit_review_parameters.py` so strict mode can reuse layout evidence
  and adapter config instead of doing expensive backend perturbation for every
  parameter by default.

Acceptance:

- Localized review controls default to adapter or backend-only workflow.
- Assembly-wide `scale_axis` on fixed-reference projects warns unless scoped.
- Strict audit remains available, but the default route stays fast.

## Validation Matrix

Use these projects as regression fixtures during implementation:

| Project | Expected lightweight result | Expected diagnostic highlights |
| --- | --- | --- |
| `mobilefan` | Warn or fail depending on strictness | Standard template, valid paths, missing/null provenance, empty mesh parameters, missing face semantics, assembly scale-axis risk, source layout/bbox issues |
| `cdb/power_bank_enclosure` | Warn | Template drift, missing provenance, strong generated-part semantics, adapter pattern, imported PCB reference topology warnings |
| New scaffolded assembly | Pass | Standard template, safe paths, semantic generated mesh, valid provenance, scoped adapters or backend-only parameters |

## Non-Goals

- Do not make every validation route run expensive backend perturbation.
- Do not block imported reference meshes only because they are not clean solids,
  unless the project claims they are generated deliverables.
- Do not replace CAD validation with preview diagnostics.
- Do not encourage project-specific replacement HTML templates as the solution
  to review instability.
- Do not add STL, slicer, renderer, animation, or photoreal preview scope.
