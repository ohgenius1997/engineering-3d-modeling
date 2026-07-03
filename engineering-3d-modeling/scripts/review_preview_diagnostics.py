#!/usr/bin/env python3
"""Read-only review preview diagnostics for engineering 3D model projects."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any


SCHEMA = "engineering-3d-modeling.review_preview_diagnostic.v1"
HASH_KEYS_REQUIRED = ("source_hash", "parameters_hash")
PRIVATE_REPORT_KEYS = {"_face_normals"}
BROAD_SAMPLE_KEYS = {"warnings", "errors", "samples", "sample", "pairs", "overlap_pairs"}
BROAD_PREVIEW_EFFECTS = {"scale_axis", "scale_uniform", "scale_radial", "offset_axis", "offset_radial"}
LOCAL_FEATURE_KEYWORDS = {
    "battery",
    "base",
    "boss",
    "chamfer",
    "clearance",
    "connector",
    "cut",
    "cutout",
    "fillet",
    "groove",
    "hole",
    "layout",
    "mount",
    "pcb",
    "pocket",
    "port",
    "rib",
    "slot",
    "thread",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rel(path: Path, project: Path) -> str:
    try:
        return str(path.resolve().relative_to(project.resolve()))
    except ValueError:
        return str(path)


def load_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, f"missing JSON file: {rel(path, path.parent.parent if path.parent.name == 'review' else path.parent)}"
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON in {path}: {exc}"


def add_check(report: dict[str, Any], name: str, status: str, **extra: Any) -> None:
    item = {"check": name, "status": status}
    item.update(extra)
    report["checks"].append(item)


def warn(report: dict[str, Any], code: str, message: str, **extra: Any) -> None:
    item = {"code": code, "message": message}
    item.update(extra)
    report["warnings"].append(item)


def error(report: dict[str, Any], code: str, message: str, **extra: Any) -> None:
    item = {"code": code, "message": message}
    item.update(extra)
    report["errors"].append(item)


def safe_review_asset_path(project: Path, value: Any, key: str, report: dict[str, Any]) -> Path | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        error(report, "manifest_asset_path_type", f"preview.{key} must be a string or null", key=key)
        return None
    candidate = (project / "review" / value).resolve()
    review_root = (project / "review").resolve()
    if candidate != review_root and review_root not in candidate.parents:
        error(report, "manifest_asset_path_unsafe", f"preview.{key} must stay under review/: {value}", key=key, value=value)
        return None
    return candidate


def safe_project_path(project: Path, value: Any, key: str, report: dict[str, Any]) -> Path | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        error(report, "manifest_project_path_type", f"{key} must be a string or null", key=key)
        return None
    path = Path(value)
    candidate = path.resolve() if path.is_absolute() else (project / "review" / value).resolve()
    root = project.resolve()
    if candidate != root and root not in candidate.parents:
        error(report, "manifest_project_path_unsafe", f"{key} must stay inside project: {value}", key=key, value=value)
        return None
    return candidate


def review_template_hash() -> str | None:
    template = Path(__file__).resolve().parents[1] / "assets" / "review-template" / "index.html"
    return sha256(template)


def template_summary(project: Path, report: dict[str, Any]) -> dict[str, Any]:
    path = project / "review" / "index.html"
    current = sha256(path)
    expected = review_template_hash()
    summary = {"path": "review/index.html", "exists": path.is_file(), "sha256": current, "expected_sha256": expected}
    if not path.is_file():
        error(report, "review_template_missing", "review/index.html is missing")
        summary["status"] = "fail"
    elif expected and current == expected:
        summary["status"] = "pass"
        add_check(report, "review-template-identity", "pass")
    else:
        summary["status"] = "warn"
        warn(report, "review_template_drift", "review/index.html differs from the bundled review template")
        add_check(report, "review-template-identity", "warn")
    return summary


def manifest_summary(project: Path, report: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    path = project / "review" / "manifest.json"
    data, load_error = load_json(path)
    summary: dict[str, Any] = {"path": "review/manifest.json", "exists": path.is_file(), "sha256": sha256(path)}
    if load_error:
        error(report, "manifest_json", load_error)
        summary["status"] = "fail"
        return {}, summary
    if not isinstance(data, dict):
        error(report, "manifest_shape", "review/manifest.json must contain a JSON object")
        summary["status"] = "fail"
        return {}, summary
    preview = data.get("preview") if isinstance(data.get("preview"), dict) else {}
    mesh_path = safe_review_asset_path(project, preview.get("mesh_json"), "mesh_json", report)
    adapter_path = safe_review_asset_path(project, preview.get("adapter_js"), "adapter_js", report)
    versions = data.get("versions") if isinstance(data.get("versions"), dict) else {}
    current = versions.get("current") if isinstance(versions.get("current"), dict) else {}
    safe_project_path(project, current.get("source"), "versions.current.source", report)
    safe_project_path(project, current.get("step"), "versions.current.step", report)
    summary.update(
        {
            "status": "fail" if any(item.get("code", "").startswith("manifest_") for item in report["errors"]) else "pass",
            "mesh_json": preview.get("mesh_json"),
            "mesh_path": rel(mesh_path, project) if mesh_path else None,
            "adapter_js": preview.get("adapter_js"),
            "adapter_path": rel(adapter_path, project) if adapter_path else None,
            "mesh_closed": preview.get("mesh_closed", True),
        }
    )
    if summary["status"] == "pass":
        add_check(report, "manifest-asset-paths", "pass")
    return data, summary


def face_indices(face: Any) -> list[int] | None:
    raw = face.get("indices") if isinstance(face, dict) else face
    if not isinstance(raw, list) or len(raw) < 3:
        return None
    indices: list[int] = []
    for value in raw:
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        indices.append(value)
    return indices


def face_part_id(face: Any) -> str:
    if isinstance(face, dict):
        value = face.get("part_id") or face.get("part") or ""
        return value if isinstance(value, str) else ""
    return ""


def face_feature_id(face: Any) -> str:
    if isinstance(face, dict) and isinstance(face.get("feature_id"), str):
        return face["feature_id"]
    return ""


def finite_vertex(vertex: Any) -> bool:
    return (
        isinstance(vertex, list)
        and len(vertex) == 3
        and all(not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value)) for value in vertex)
    )


def vertex_key(vertex: Any) -> tuple[float, float, float]:
    return tuple(round(float(value), 6) for value in vertex[:3])  # type: ignore[index, return-value]


def triangle_degenerate(vertices: list[Any], indices: list[int]) -> bool:
    if len(indices) < 3:
        return True
    a, b, c = (vertices[indices[0]], vertices[indices[1]], vertices[indices[2]])
    ax, ay, az = (float(v) for v in a)
    bx, by, bz = (float(v) for v in b)
    cx, cy, cz = (float(v) for v in c)
    ab = (bx - ax, by - ay, bz - az)
    ac = (cx - ax, cy - ay, cz - az)
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    return sum(component * component for component in cross) <= 1e-18


def part_reference_map(manifest: dict[str, Any]) -> dict[str, bool]:
    out: dict[str, bool] = {}
    parts = manifest.get("parts")
    if not isinstance(parts, list):
        return out
    for part in parts:
        if not isinstance(part, dict) or not isinstance(part.get("id"), str):
            continue
        text = " ".join(
            str(part.get(key, ""))
            for key in ["id", "kind", "role", "type", "source", "category", "provenance"]
        ).lower()
        out[part["id"]] = (
            part.get("generated") is False
            or part.get("fixed") is True
            or any(token in text for token in ["reference", "fixed", "import", "purchased", "component"])
        )
    return out


def is_reference_part(part_id: str, part_refs: dict[str, bool]) -> bool:
    if part_refs.get(part_id):
        return True
    lowered = part_id.lower()
    return any(token in lowered for token in ["reference", "fixed", "import", "pcb", "battery"])


def bbox_from_points(points: list[Any]) -> dict[str, list[float]] | None:
    if not points:
        return None
    mins = [min(float(point[i]) for point in points) for i in range(3)]
    maxs = [max(float(point[i]) for point in points) for i in range(3)]
    return {"min": mins, "max": maxs}


def bboxes_overlap(a: dict[str, list[float]], b: dict[str, list[float]]) -> bool:
    return all(a["min"][axis] <= b["max"][axis] and b["min"][axis] <= a["max"][axis] for axis in range(3))


def color_transparent(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip().lower()
    if text.startswith("rgba(") and text.endswith(")"):
        parts = [part.strip() for part in text[5:-1].split(",")]
        if len(parts) >= 4:
            try:
                return float(parts[3]) < 0.98
            except ValueError:
                return False
    return False


def semantic_value_present(value: Any) -> bool:
    return isinstance(value, list) and len(value) == 3 and all(isinstance(item, (int, float)) for item in value)


def mesh_summary(project: Path, manifest: dict[str, Any], report: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    preview = manifest.get("preview") if isinstance(manifest.get("preview"), dict) else {}
    mesh_path = safe_review_asset_path(project, preview.get("mesh_json"), "mesh_json", report)
    if mesh_path is None:
        warn(report, "preview_mesh_missing", "review manifest does not declare preview.mesh_json")
        return {"path": None, "exists": False, "status": "missing"}, {"face_normals": []}
    summary: dict[str, Any] = {"path": rel(mesh_path, project), "exists": mesh_path.is_file(), "sha256": sha256(mesh_path)}
    if not mesh_path.is_file():
        warn(report, "preview_mesh_file_missing", f"declared preview mesh does not exist: {rel(mesh_path, project)}")
        summary["status"] = "missing"
        return summary, {"face_normals": []}
    data, load_error = load_json(mesh_path)
    if load_error or not isinstance(data, dict):
        error(report, "preview_mesh_json", load_error or "preview mesh must contain a JSON object")
        summary["status"] = "invalid"
        return summary, {"face_normals": []}
    vertices = data.get("vertices")
    faces = data.get("faces")
    if not isinstance(vertices, list) or not isinstance(faces, list) or not vertices or not faces:
        error(report, "preview_mesh_shape", "preview mesh must contain non-empty vertices and faces lists")
        summary["status"] = "invalid"
        return summary, {"face_normals": []}

    invalid_vertices = [index for index, vertex in enumerate(vertices) if not finite_vertex(vertex)]
    if invalid_vertices:
        error(report, "preview_mesh_vertices_invalid", "preview mesh has non-finite or malformed vertices", indices=invalid_vertices[:10])

    edge_counts: Counter[tuple[tuple[float, float, float], tuple[float, float, float]]] = Counter()
    part_face_counts: Counter[str] = Counter()
    feature_face_counts: Counter[str] = Counter()
    degenerate_by_part: Counter[str] = Counter()
    part_points: dict[str, list[Any]] = defaultdict(list)
    part_refs = part_reference_map(manifest)
    missing_feature = 0
    missing_world_point = 0
    missing_normal = 0
    transparent_parts: set[str] = set()
    face_normals: list[tuple[str, list[float], list[float]]] = []

    for face_index, face in enumerate(faces):
        indices = face_indices(face)
        if indices is None:
            error(report, "preview_mesh_face_indices_invalid", f"preview mesh face {face_index} must contain integer indices")
            continue
        out_of_range = [index for index in indices if index < 0 or index >= len(vertices)]
        if out_of_range:
            error(report, "preview_mesh_face_index_out_of_range", f"preview mesh face {face_index} has out-of-range indices", indices=out_of_range[:10])
            continue
        part_id = face_part_id(face) or "default"
        feature_id = face_feature_id(face)
        part_face_counts[part_id] += 1
        if feature_id:
            feature_face_counts[feature_id] += 1
        elif not is_reference_part(part_id, part_refs):
            missing_feature += 1
        if isinstance(face, dict):
            if not semantic_value_present(face.get("world_point")) and not is_reference_part(part_id, part_refs):
                missing_world_point += 1
            if not semantic_value_present(face.get("normal")) and not is_reference_part(part_id, part_refs):
                missing_normal += 1
            if color_transparent(face.get("color")):
                transparent_parts.add(part_id)
            if semantic_value_present(face.get("normal")) and semantic_value_present(face.get("world_point")):
                face_normals.append((part_id, [float(v) for v in face["normal"]], [float(v) for v in face["world_point"]]))
        elif not is_reference_part(part_id, part_refs):
            missing_feature += 1
            missing_world_point += 1
            missing_normal += 1
        if triangle_degenerate(vertices, indices):
            degenerate_by_part[part_id] += 1
        for index in indices:
            part_points[part_id].append(vertices[index])
        for i, a in enumerate(indices):
            b = indices[(i + 1) % len(indices)]
            edge = tuple(sorted((vertex_key(vertices[a]), vertex_key(vertices[b]))))
            edge_counts[edge] += 1

    manifest_parts = {
        part.get("id")
        for part in manifest.get("parts", [])
        if isinstance(part, dict) and isinstance(part.get("id"), str)
    }
    mesh_parts = set(part_face_counts)
    if manifest_parts and mesh_parts - manifest_parts - {"default"}:
        warn(report, "mesh_part_not_in_manifest", "preview mesh has part_id values not declared in manifest.parts", parts=sorted(mesh_parts - manifest_parts - {"default"}))
    if manifest_parts and manifest_parts - mesh_parts:
        warn(report, "manifest_part_not_in_mesh", "manifest.parts includes ids not present in preview mesh", parts=sorted(manifest_parts - mesh_parts))

    project_info = manifest.get("project") if isinstance(manifest.get("project"), dict) else {}
    if project_info.get("kind") == "part" and len(mesh_parts - {"default"}) > 1:
        warn(report, "single_part_multiple_part_ids", "single part preview mesh has multiple part_id groups; use feature_id for sub-features", parts=sorted(mesh_parts))

    open_edges = [edge for edge, count in edge_counts.items() if count == 1]
    nonmanifold_edges = [edge for edge, count in edge_counts.items() if count > 2]
    mesh_closed = preview.get("mesh_closed", True)
    if mesh_closed is not False and open_edges:
        generated_parts = [part for part in mesh_parts if not is_reference_part(part, part_refs)]
        if generated_parts:
            error(report, "preview_mesh_open_boundary", f"preview mesh has {len(open_edges)} open boundary edges by coordinate-key topology")
        else:
            warn(report, "preview_reference_open_boundary", f"reference preview mesh has {len(open_edges)} open boundary edges")
    if nonmanifold_edges:
        warn(report, "preview_mesh_nonmanifold_edges", f"preview mesh has {len(nonmanifold_edges)} non-manifold edges by coordinate-key topology")
    if missing_feature or missing_world_point or missing_normal:
        warn(
            report,
            "preview_mesh_semantic_metadata_missing",
            "generated reviewable faces are missing semantic metadata",
            missing_feature_id=missing_feature,
            missing_world_point=missing_world_point,
            missing_normal=missing_normal,
        )
    if degenerate_by_part:
        warn(report, "preview_mesh_degenerate_faces", "preview mesh contains degenerate faces", by_part=dict(degenerate_by_part))

    part_bboxes = {part_id: bbox_from_points(points) for part_id, points in part_points.items()}
    part_bboxes = {part_id: bbox for part_id, bbox in part_bboxes.items() if bbox is not None}
    summary.update(
        {
            "status": "invalid" if any(item.get("code", "").startswith("preview_mesh") and item.get("code") not in {"preview_mesh_semantic_metadata_missing", "preview_mesh_degenerate_faces", "preview_mesh_nonmanifold_edges"} for item in report["errors"]) else "pass",
            "vertex_count": len(vertices),
            "face_count": len(faces),
            "part_count": len(part_face_counts),
            "feature_count": len(feature_face_counts),
            "part_face_counts": dict(part_face_counts),
            "feature_face_counts": dict(feature_face_counts),
            "semantic_metadata": {
                "missing_feature_id_faces": missing_feature,
                "missing_world_point_faces": missing_world_point,
                "missing_normal_faces": missing_normal,
            },
            "degenerate_faces": dict(degenerate_by_part),
            "open_edge_count": len(open_edges),
            "nonmanifold_edge_count": len(nonmanifold_edges),
            "part_bboxes": part_bboxes,
            "transparent_parts": sorted(transparent_parts),
            "provenance": data.get("provenance") if isinstance(data.get("provenance"), dict) else {},
            "parameters": data.get("parameters") if isinstance(data.get("parameters"), dict) else {},
        }
    )
    if not any(item.get("code", "").startswith("preview_mesh") for item in report["errors"]):
        add_check(report, "preview-mesh-shape-topology", "pass")
    return summary, {"face_normals": face_normals}


def provenance_summary(project: Path, manifest: dict[str, Any], mesh: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    provenance = mesh.get("provenance") if isinstance(mesh.get("provenance"), dict) else {}
    preview = manifest.get("preview") if isinstance(manifest.get("preview"), dict) else {}
    adapter_path = safe_review_asset_path(project, preview.get("adapter_js"), "adapter_js", report)
    summary: dict[str, Any] = {"status": "current", "missing": [], "stale": [], "metadata_drift": [], "recorded": provenance}
    if mesh.get("status") == "missing":
        summary["status"] = "unknown"
        summary["missing"].append("mesh")
        return summary
    if not provenance:
        summary["status"] = "unknown"
        summary["missing"].append("provenance")
        warn(report, "preview_provenance_missing", "preview mesh provenance is missing")
        return summary
    comparisons = {
        "source_hash": sha256(project / "source" / "model.py"),
        "parameters_hash": sha256(project / "parameters.yaml"),
        "spec_hash": sha256(project / "spec" / "current.yaml"),
        "manifest_hash": sha256(project / "review" / "manifest.json"),
    }
    if adapter_path is not None:
        comparisons["adapter_hash"] = sha256(adapter_path)
        if not provenance.get("adapter_path"):
            summary["missing"].append("adapter_path")
    required = list(HASH_KEYS_REQUIRED)
    if adapter_path is not None:
        required.append("adapter_hash")
    for key in required:
        if not provenance.get(key):
            summary["missing"].append(key)
    for key, current in comparisons.items():
        recorded = provenance.get(key)
        if not recorded or not current:
            continue
        if str(recorded).lower() != str(current).lower():
            if key in {"source_hash", "parameters_hash", "adapter_hash"}:
                summary["stale"].append(key)
            else:
                summary["metadata_drift"].append(key)
    if summary["stale"]:
        summary["status"] = "stale"
        warn(report, "preview_provenance_stale", "preview provenance hash mismatch", stale=summary["stale"])
    elif summary["missing"]:
        summary["status"] = "unknown"
        warn(report, "preview_provenance_unknown", "preview provenance is missing required hash fields", missing=summary["missing"])
    elif summary["metadata_drift"]:
        summary["status"] = "warning"
        warn(report, "preview_provenance_metadata_drift", "preview metadata hashes changed without source/parameter/adapter drift", metadata_drift=summary["metadata_drift"])
    else:
        add_check(report, "preview-provenance", "pass")
    return summary


def adapter_summary(project: Path, manifest: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    preview = manifest.get("preview") if isinstance(manifest.get("preview"), dict) else {}
    adapter_path = safe_review_asset_path(project, preview.get("adapter_js"), "adapter_js", report)
    parameters = manifest.get("parameters") if isinstance(manifest.get("parameters"), list) else []
    adapter_parameters = [
        param.get("id")
        for param in parameters
        if isinstance(param, dict) and isinstance(param.get("preview"), dict) and param["preview"].get("effect") == "adapter"
    ]
    summary = {"declared": adapter_path is not None, "path": rel(adapter_path, project) if adapter_path else None, "exists": bool(adapter_path and adapter_path.is_file()), "sha256": sha256(adapter_path) if adapter_path else None, "adapter_parameter_ids": adapter_parameters, "status": "not_declared"}
    if adapter_parameters and adapter_path is None:
        error(report, "preview_adapter_missing", "adapter-backed parameters require preview.adapter_js", parameter_ids=adapter_parameters)
        summary["status"] = "missing"
    elif adapter_path is not None and adapter_path.suffix.lower() != ".js":
        error(report, "preview_adapter_extension", "preview.adapter_js must point to a JavaScript file")
        summary["status"] = "invalid"
    elif adapter_path is not None and not adapter_path.is_file():
        error(report, "preview_adapter_file_missing", f"preview adapter does not exist: {rel(adapter_path, project)}")
        summary["status"] = "missing"
    elif adapter_path is not None:
        summary["status"] = "declared"
        add_check(report, "preview-adapter-path", "pass")
    return summary


def rendering_risk_summary(
    manifest: dict[str, Any],
    mesh: dict[str, Any],
    report: dict[str, Any],
    *,
    face_normals: list[tuple[str, list[float], list[float]]] | None = None,
) -> dict[str, Any]:
    project_info = manifest.get("project") if isinstance(manifest.get("project"), dict) else {}
    part_bboxes = mesh.get("part_bboxes") if isinstance(mesh.get("part_bboxes"), dict) else {}
    transparent_parts = mesh.get("transparent_parts") if isinstance(mesh.get("transparent_parts"), list) else []
    risks: list[str] = []
    overlaps: list[list[str]] = []
    part_ids = sorted(part_bboxes)
    for index, part_a in enumerate(part_ids):
        for part_b in part_ids[index + 1 :]:
            if bboxes_overlap(part_bboxes[part_a], part_bboxes[part_b]):
                overlaps.append([part_a, part_b])
    if overlaps and (project_info.get("kind") == "assembly" or len(part_ids) > 1):
        risks.append("bbox_overlap")
        warn(report, "assembly_rendering_bbox_overlap", "assembly preview has overlapping part bounding boxes; this is rendering risk, not proof of CAD collision", pairs=overlaps[:10])
    if transparent_parts:
        risks.append("transparent_parts")
        warn(report, "assembly_rendering_transparency", "transparent preview parts can show painter-sort artifacts", parts=transparent_parts)
    face_counts = mesh.get("part_face_counts") if isinstance(mesh.get("part_face_counts"), dict) else {}
    large_reference = [
        part_id
        for part_id, count in face_counts.items()
        if isinstance(count, int) and count > 1000 and any(token in str(part_id).lower() for token in ["reference", "fixed", "import", "pcb", "battery"])
    ]
    if large_reference:
        risks.append("large_reference_group")
        warn(report, "assembly_rendering_large_reference_group", "large imported/reference preview groups may skip detailed edge sorting", parts=large_reference)
    near_coplanar = []
    normals = face_normals or []
    for idx, first in enumerate(normals[:300]):
        part_a, normal_a, point_a = first
        for part_b, normal_b, point_b in normals[idx + 1 : 300]:
            if part_a == part_b:
                continue
            dot = abs(sum(normal_a[axis] * normal_b[axis] for axis in range(3)))
            if dot < 0.995:
                continue
            distance = abs(sum(normal_a[axis] * (point_b[axis] - point_a[axis]) for axis in range(3)))
            if distance <= 1e-4:
                near_coplanar.append([part_a, part_b])
                break
        if near_coplanar:
            break
    if near_coplanar:
        risks.append("near_coplanar_surfaces")
        warn(report, "assembly_rendering_near_coplanar", "near-coplanar generated surfaces can flicker or sort incorrectly in review preview", pairs=near_coplanar[:5])
    return {"status": "warning" if risks else "clear", "risks": sorted(set(risks)), "overlap_pairs": overlaps[:20], "transparent_parts": transparent_parts}


def control_risk_summary(manifest: dict[str, Any], mesh: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    project_info = manifest.get("project") if isinstance(manifest.get("project"), dict) else {}
    part_bboxes = mesh.get("part_bboxes") if isinstance(mesh.get("part_bboxes"), dict) else {}
    has_reference = any(any(token in part_id.lower() for token in ["reference", "fixed", "import", "pcb", "battery"]) for part_id in part_bboxes)
    risks: list[dict[str, Any]] = []
    parameters = manifest.get("parameters") if isinstance(manifest.get("parameters"), list) else []
    for param in parameters:
        if not isinstance(param, dict):
            continue
        preview = param.get("preview") if isinstance(param.get("preview"), dict) else {}
        effect = preview.get("effect")
        parameter_id = str(param.get("id", ""))
        text = " ".join(str(param.get(key, "")) for key in ["id", "label", "role"]).lower()
        if project_info.get("kind") == "assembly" and effect in BROAD_PREVIEW_EFFECTS and has_reference:
            item = {"parameter_id": parameter_id, "risk": "broad_effect_on_reference_parts", "effect": effect}
            risks.append(item)
            warn(report, "review_control_broad_assembly_effect", "assembly review control may transform fixed/reference preview parts", **item)
        local_terms = sorted(term for term in LOCAL_FEATURE_KEYWORDS if term in text)
        if local_terms and effect not in {None, "adapter"}:
            item = {"parameter_id": parameter_id, "risk": "localized_feature_without_adapter", "effect": effect, "terms": local_terms}
            risks.append(item)
            warn(report, "review_control_localized_without_adapter", "localized feature controls should use adapter preview or stay backend-only", **item)
    return {"status": "warning" if risks else "clear", "risks": risks}


def classify_trust(report: dict[str, Any], provenance: dict[str, Any], mesh: dict[str, Any]) -> str:
    if report["errors"]:
        return "invalid"
    if mesh.get("status") in {"missing"}:
        return "unknown"
    if provenance.get("status") == "stale":
        return "stale"
    if provenance.get("status") == "unknown":
        return "unknown"
    if report["warnings"] or provenance.get("status") == "warning":
        return "warning"
    return "current"


def diagnose(project: Path) -> dict[str, Any]:
    project = project.expanduser().resolve()
    report: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": utc_now(),
        "project": str(project),
        "status": "pass",
        "trust": {"preview": "unknown", "reason": ""},
        "checks": [],
        "warnings": [],
        "errors": [],
        "template": {},
        "manifest": {},
        "mesh": {},
        "provenance": {},
        "rendering_risk": {},
        "assembly_overlap_risk": {},
        "adapter": {},
        "review_controls": {},
    }
    report["template"] = template_summary(project, report)
    manifest, manifest_info = manifest_summary(project, report)
    report["manifest"] = manifest_info
    if manifest:
        mesh, mesh_private = mesh_summary(project, manifest, report)
        report["mesh"] = mesh
        report["adapter"] = adapter_summary(project, manifest, report)
        report["provenance"] = provenance_summary(project, manifest, report["mesh"], report)
        report["rendering_risk"] = rendering_risk_summary(
            manifest,
            report["mesh"],
            report,
            face_normals=mesh_private.get("face_normals", []),
        )
        report["assembly_overlap_risk"] = {
            "status": "warning" if report["rendering_risk"].get("overlap_pairs") else "clear",
            "pairs": report["rendering_risk"].get("overlap_pairs", []),
        }
        report["review_controls"] = control_risk_summary(manifest, report["mesh"], report)
    preview_trust = classify_trust(report, report.get("provenance", {}), report.get("mesh", {}))
    reason = ""
    if preview_trust == "invalid" and report["errors"]:
        reason = str(report["errors"][0].get("code"))
    elif preview_trust == "unknown":
        missing = report.get("provenance", {}).get("missing", [])
        reason = "missing " + ", ".join(missing) if missing else "preview freshness cannot be proved"
    elif preview_trust == "stale":
        reason = "stale " + ", ".join(report.get("provenance", {}).get("stale", []))
    elif preview_trust == "warning":
        reason = str(report["warnings"][0].get("code")) if report["warnings"] else "warning"
    report["trust"] = {"preview": preview_trust, "reason": reason}
    report["status"] = "fail" if preview_trust == "invalid" else ("warn" if preview_trust in {"warning", "unknown", "stale"} else "pass")
    return report


def _is_private_key(key: str) -> bool:
    return key.startswith("_") or key in PRIVATE_REPORT_KEYS


def _should_bound_list(key: str) -> bool:
    lowered = key.lower()
    return lowered in BROAD_SAMPLE_KEYS or lowered.endswith("_samples") or lowered.endswith("_pairs")


def _sanitize_public(value: Any, *, key: str = "", max_examples: int = 20) -> Any:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for child_key, child_value in value.items():
            if not isinstance(child_key, str) or _is_private_key(child_key):
                continue
            if isinstance(child_value, list) and _should_bound_list(child_key):
                out[child_key] = [
                    _sanitize_public(item, key=child_key, max_examples=max_examples)
                    for item in child_value[:max_examples]
                ]
                if len(child_value) > max_examples:
                    out.setdefault(f"{child_key}_total", len(child_value))
                    out.setdefault(f"{child_key}_truncated", len(child_value) - max_examples)
            else:
                out[child_key] = _sanitize_public(child_value, key=child_key, max_examples=max_examples)
        return out
    if isinstance(value, list):
        items = value[:max_examples] if _should_bound_list(key) else value
        return [_sanitize_public(item, key=key, max_examples=max_examples) for item in items]
    return value


def public_report(report: dict[str, Any], *, max_examples: int = 20) -> dict[str, Any]:
    """Return a bounded diagnostic report suitable for logs and persistence."""
    sanitized = _sanitize_public(report, max_examples=max_examples)
    if not isinstance(sanitized, dict):
        return {}
    warnings = report.get("warnings")
    errors = report.get("errors")
    if isinstance(warnings, list):
        sanitized["warning_count"] = len(warnings)
    if isinstance(errors, list):
        sanitized["error_count"] = len(errors)
    return sanitized


def compact_summary(report: dict[str, Any]) -> dict[str, Any]:
    report = public_report(report)
    return {
        "status": report.get("status"),
        "trust": report.get("trust", {}),
        "template": report.get("template", {}),
        "manifest": report.get("manifest", {}),
        "mesh": {
            key: value
            for key, value in report.get("mesh", {}).items()
            if key not in {"_face_normals", "part_bboxes"}
        },
        "provenance": report.get("provenance", {}),
        "rendering_risk": report.get("rendering_risk", {}),
        "adapter": report.get("adapter", {}),
        "review_controls": report.get("review_controls", {}),
        "warning_count": report.get("warning_count", len(report.get("warnings", []))),
        "error_count": report.get("error_count", len(report.get("errors", []))),
    }
