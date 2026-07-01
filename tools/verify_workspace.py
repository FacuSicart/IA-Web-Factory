#!/usr/bin/env python3
"""
tools/verify_workspace.py — Workspace Health Check.

Verifies the structural integrity of a workspace without modifying any files.

Usage:
    python tools/verify_workspace.py <workspace_name>
    python tools/verify_workspace.py fitzone-studio

Exit codes:
    0 — workspace is healthy (warnings are non-fatal)
    1 — one or more ERROR-level findings
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKSPACES_ROOT = REPO_ROOT / "workspaces"

_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_RED = "\033[91m"
_RESET = "\033[0m"

OK = f"{_GREEN}OK{_RESET}"
WARN = f"{_YELLOW}WARNING{_RESET}"
ERR = f"{_RED}ERROR{_RESET}"


def _ok(msg: str) -> None:
    print(f"  {OK}  {msg}")


def _warn(msg: str) -> None:
    print(f"  {WARN}  {msg}")


def _err(msg: str) -> None:
    print(f"  {ERR}  {msg}")


REQUIRED_DIRS = [
    "artifacts",
    "output/site",
    "assets",
    "executions",
    "references",
    "notes",
    "brand",
]

REQUIRED_ARTIFACTS = [
    "project.json",
    "business_profile.json",
    "assets.json",
    "functional_spec.json",
    "layout.json",
    "branding.json",
    "content.json",
    "page_spec.json",
    "qa_report.json",
    "pipeline_result.json",
]

SITE_FILES = ["index.html", "styles.css", "script.js"]


def check_workspace_exists(root: Path, errors: list) -> bool:
    if not root.exists():
        _err(f"Workspace directory does not exist: {root}")
        errors.append(f"Workspace not found: {root}")
        return False
    _ok(f"Workspace root: {root}")
    return True


def check_workspace_json(root: Path, errors: list) -> None:
    print("\n[Metadata]")
    meta_path = root / "workspace.json"
    if not meta_path.exists():
        _err("workspace.json missing")
        errors.append("workspace.json missing")
        return
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception as exc:
        _err(f"workspace.json is not valid JSON: {exc}")
        errors.append("workspace.json parse error")
        return

    for key in ("workspace", "created_at", "status"):
        if key in data:
            _ok(f"workspace.json has '{key}': {data[key]}")
        else:
            _warn(f"workspace.json missing field: '{key}'")

    executions_count = data.get("executions_count", 0)
    last_execution = data.get("last_execution", "none")
    _ok(f"Executions: {executions_count} (last: {last_execution})")


def check_directory_structure(root: Path, errors: list) -> None:
    print("\n[Directory structure]")
    for rel in REQUIRED_DIRS:
        path = root / rel
        if path.exists():
            _ok(f"{rel}/")
        else:
            _warn(f"Missing directory: {rel}/")


def check_brief(root: Path, errors: list) -> None:
    print("\n[Brief]")
    brief_md = root / "brief.md"
    brief_txt = root / "brief.txt"
    if brief_md.exists():
        size = brief_md.stat().st_size
        _ok(f"brief.md ({size} bytes)")
    elif brief_txt.exists():
        size = brief_txt.stat().st_size
        _warn(f"brief.txt found ({size} bytes) — prefer brief.md")
    else:
        _err("No brief file found (brief.md or brief.txt)")
        errors.append("No brief file found")


def check_artifacts(root: Path, errors: list) -> None:
    print("\n[Artifacts]")
    artifacts_dir = root / "artifacts"
    if not artifacts_dir.exists():
        _warn("artifacts/ directory not found — pipeline may not have run yet")
        return

    present = []
    missing = []
    for artifact in REQUIRED_ARTIFACTS:
        path = artifacts_dir / artifact
        if path.exists():
            present.append(artifact)
        else:
            missing.append(artifact)

    _ok(f"{len(present)}/{len(REQUIRED_ARTIFACTS)} artifacts present")

    if "pipeline_result.json" in present:
        try:
            result = json.loads((artifacts_dir / "pipeline_result.json").read_text(encoding="utf-8"))
            status = result.get("status", "unknown")
            qa = result.get("qa_passed", "unknown")
            duration = result.get("duration_seconds", 0)
            _ok(f"pipeline_result.json: status={status}, qa_passed={qa}, duration={duration}s")
        except Exception:
            _warn("pipeline_result.json exists but could not be parsed")

    if missing:
        for m in missing:
            _warn(f"Artifact missing: {m}")


def check_site_output(root: Path, errors: list) -> None:
    print("\n[Site output]")
    site_dir = root / "output" / "site"
    if not site_dir.exists():
        _warn("output/site/ not found — site not generated yet")
        return

    for filename in SITE_FILES:
        path = site_dir / filename
        if path.exists():
            size = path.stat().st_size
            _ok(f"output/site/{filename} ({size} bytes)")
        else:
            _warn(f"output/site/{filename} missing")


def check_executions(root: Path) -> None:
    print("\n[Executions]")
    exec_dir = root / "executions"
    if not exec_dir.exists():
        _warn("executions/ directory not found")
        return

    runs = sorted([d for d in exec_dir.iterdir() if d.is_dir() and d.name.startswith("run-")])
    if not runs:
        _warn("No execution runs found")
        return

    _ok(f"Found {len(runs)} execution run(s): {', '.join(d.name for d in runs)}")

    latest = runs[-1]
    for subdir in ("artifacts", "output/site", "logs"):
        p = latest / subdir
        if p.exists():
            _ok(f"  {latest.name}/{subdir}/")
        else:
            _warn(f"  {latest.name}/{subdir}/ missing")

    exec_json = latest / "execution.json"
    if exec_json.exists():
        try:
            data = json.loads(exec_json.read_text(encoding="utf-8"))
            _ok(f"  {latest.name}/execution.json: status={data.get('status')}, qa={data.get('qa_passed')}")
        except Exception:
            _warn(f"  {latest.name}/execution.json cannot be parsed")


def check_assets(root: Path) -> None:
    print("\n[Assets]")
    assets_dir = root / "assets"
    if not assets_dir.exists():
        _warn("assets/ directory not found")
        return

    all_assets = list(assets_dir.rglob("*"))
    files = [f for f in all_assets if f.is_file()]
    if files:
        _ok(f"assets/ contains {len(files)} file(s)")
        for f in files[:5]:
            _ok(f"  {f.relative_to(root)}")
        if len(files) > 5:
            _ok(f"  ... and {len(files) - 5} more")
    else:
        _warn("assets/ directory is empty — no client assets uploaded")


def check_optional_dirs(root: Path) -> None:
    print("\n[Optional workspace data]")
    for name in ("references", "notes", "brand"):
        d = root / name
        if d.exists():
            files = [f for f in d.rglob("*") if f.is_file()]
            if files:
                _ok(f"{name}/: {len(files)} file(s)")
            else:
                _ok(f"{name}/: exists (empty)")


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Usage: python tools/verify_workspace.py <workspace_name>")
        print(f"\nAvailable workspaces:")
        if WORKSPACES_ROOT.exists():
            for d in sorted(WORKSPACES_ROOT.iterdir()):
                if d.is_dir() and (d / "workspace.json").exists():
                    print(f"  - {d.name}")
        else:
            print("  (none — workspaces/ directory does not exist)")
        return 1

    workspace_name = sys.argv[1]
    root = WORKSPACES_ROOT / workspace_name

    print("=" * 60)
    print(f"  AI Web Factory — Workspace Health Check")
    print(f"  Workspace: {workspace_name}")
    print("=" * 60)

    errors: list[str] = []

    if not check_workspace_exists(root, errors):
        return 1

    check_workspace_json(root, errors)
    check_directory_structure(root, errors)
    check_brief(root, errors)
    check_artifacts(root, errors)
    check_site_output(root, errors)
    check_executions(root)
    check_assets(root)
    check_optional_dirs(root)

    print("\n" + "=" * 60)
    if errors:
        print(f"\n\033[91mRESULT: {len(errors)} error(s) found.\033[0m\n")
        for e in errors:
            print(f"  - {e}")
        return 1
    else:
        print(f"\n\033[92mRESULT: Workspace '{workspace_name}' is healthy.\033[0m\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
