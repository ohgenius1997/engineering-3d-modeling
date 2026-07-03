#!/usr/bin/env python3
"""Diagnose review preview stability without mutating the model project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import review_preview_diagnostics


def human_summary(report: dict) -> str:
    trust = report.get("trust", {})
    mesh = report.get("mesh", {})
    template = report.get("template", {})
    provenance = report.get("provenance", {})
    rendering = report.get("rendering_risk", {})
    adapter = report.get("adapter", {})
    lines = [
        f"Status: {report.get('status')}",
        f"Preview trust: {trust.get('preview')} ({trust.get('reason') or 'no issue'})",
        f"Template: {template.get('status')} {template.get('path')}",
        f"Mesh: {mesh.get('status')} {mesh.get('path') or 'none'} vertices={mesh.get('vertex_count', 0)} faces={mesh.get('face_count', 0)}",
        f"Provenance: {provenance.get('status', 'unknown')}",
        f"Rendering risk: {rendering.get('status', 'unknown')}",
        f"Adapter: {adapter.get('status', 'not_declared')}",
        f"Warnings: {report.get('warning_count', len(report.get('warnings', [])))}",
        f"Errors: {report.get('error_count', len(report.get('errors', [])))}",
    ]
    for item in report.get("errors", [])[:8]:
        lines.append(f"ERROR {item.get('code')}: {item.get('message')}")
    for item in report.get("warnings", [])[:8]:
        lines.append(f"WARN {item.get('code')}: {item.get('message')}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_path", help="Model project root")
    parser.add_argument("--format", choices=["summary", "json"], default="summary")
    parser.add_argument("--adapter-smoke", action="store_true", help="Reserved for future Node adapter execution; currently not implemented")
    parser.add_argument("--backend-smoke", action="store_true", help="Reserved for future backend perturbation; currently not implemented")
    args = parser.parse_args()

    report = review_preview_diagnostics.diagnose(Path(args.project_path))
    if args.adapter_smoke:
        report.setdefault("warnings", []).append(
            {
                "code": "adapter_smoke_not_implemented",
                "message": "--adapter-smoke is reserved but not implemented; no adapter code was executed",
            }
        )
    if args.backend_smoke:
        report.setdefault("warnings", []).append(
            {
                "code": "backend_smoke_not_implemented",
                "message": "--backend-smoke is reserved but not implemented; no backend code was imported",
            }
        )
    if (args.adapter_smoke or args.backend_smoke) and report.get("status") == "pass":
        report["status"] = "warn"
        if report.get("trust", {}).get("preview") == "current":
            report["trust"] = {"preview": "warning", "reason": "requested smoke check is not implemented"}

    public = review_preview_diagnostics.public_report(report)
    if args.format == "json":
        print(json.dumps(public, indent=2, ensure_ascii=False))
    else:
        print(human_summary(review_preview_diagnostics.public_report(report, max_examples=8)))
    return 0 if report.get("status") != "fail" else 1


if __name__ == "__main__":
    raise SystemExit(main())
