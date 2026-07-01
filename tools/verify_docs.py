#!/usr/bin/env python3
"""
tools/verify_docs.py — Documentation Health Check.

Verifies that key documentation claims (component count, agent count,
test count, themes, version) match the actual project state on disk.

Usage:
    python tools/verify_docs.py

Exit codes:
    0 — all checks passed (warnings are non-fatal)
    1 — one or more ERROR-level findings
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# ── ANSI colours ──────────────────────────────────────────────────────────────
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


# ── Actual counts from disk ───────────────────────────────────────────────────

def count_components() -> int:
    return len(list((REPO_ROOT / "components").rglob("component.html.j2")))


def count_themes() -> int:
    return len(list((REPO_ROOT / "themes").glob("*/variables.css")))


def count_agents() -> int:
    agents_dir = REPO_ROOT / "agents"
    return len([
        f for f in agents_dir.glob("*.py")
        if f.name != "__init__.py" and not f.name.startswith("_")
    ])


def count_tests() -> int:
    tests_dir = REPO_ROOT / "tests"
    count = 0
    for test_file in tests_dir.glob("test_*.py"):
        source = test_file.read_text(encoding="utf-8")
        count += len(re.findall(r"^\s*def (test_\w+)\s*\(", source, re.MULTILINE))
    return count


def get_actual_version() -> str:
    context = (REPO_ROOT / "CONTEXT.md").read_text(encoding="utf-8")
    match = re.search(r"\*\*(v\d+\.\d+[\.\d]*)\*\*", context)
    return match.group(1) if match else "unknown"


def count_mock_industries() -> int:
    mocks_dir = REPO_ROOT / "mocks"
    if not mocks_dir.exists():
        return 0
    return len([d for d in mocks_dir.iterdir() if d.is_dir() and not d.name.startswith(".")])


# ── Extract claimed values from docs ─────────────────────────────────────────

def _extract_int(text: str, pattern: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def _check_doc_claim(
    doc_path: Path,
    pattern: str,
    actual: int,
    label: str,
    errors: list,
) -> None:
    if not doc_path.exists():
        _warn(f"{doc_path.name} not found — skipping {label} check")
        return
    text = doc_path.read_text(encoding="utf-8")
    claimed = _extract_int(text, pattern)
    if claimed is None:
        _warn(f"{doc_path.name}: could not find {label} count")
        return
    if claimed == actual:
        _ok(f"{doc_path.name}: {label} = {actual}")
    else:
        _err(f"{doc_path.name}: claims {label} = {claimed}, actual = {actual}")
        errors.append(f"{doc_path.name} {label} mismatch: claimed {claimed}, actual {actual}")


# ── Individual checks ─────────────────────────────────────────────────────────

def check_version_consistency(errors: list) -> None:
    print("\n[Version]")
    version_re = r"v(\d+\.\d+[\.\d]*)"
    docs_to_check = [
        REPO_ROOT / "CONTEXT.md",
        REPO_ROOT / "START_HERE.md",
        REPO_ROOT / "docs" / "ROADMAP.md",
    ]
    versions_found: dict[str, str] = {}
    for doc in docs_to_check:
        if not doc.exists():
            continue
        text = doc.read_text(encoding="utf-8")
        # Look for the primary version declaration (bold or header)
        match = re.search(r"\*\*(v\d+\.\d+[\.\d]*)\*\*", text)
        if match:
            versions_found[doc.name] = match.group(1)

    unique = set(versions_found.values())
    if len(unique) == 1:
        v = next(iter(unique))
        _ok(f"Version consistent across docs: {v}")
    elif len(unique) == 0:
        _warn("No version declaration found in checked docs")
    else:
        for doc_name, ver in versions_found.items():
            _warn(f"{doc_name}: {ver}")
        _err(f"Version inconsistency detected: {unique}")
        errors.append(f"Version inconsistency: {unique}")


def check_component_count(errors: list) -> None:
    print("\n[Components]")
    actual = count_components()
    for doc_path, pattern in [
        (REPO_ROOT / "CONTEXT.md", r"(\d+)\s+componentes"),
        (REPO_ROOT / "docs" / "ARCHITECTURE.md", r"(\d+)\s+componentes"),
        (REPO_ROOT / ".ai" / "DEVELOPER_GUIDE.md", r"Componentes reales:\s*\**(\d+)\**"),
    ]:
        _check_doc_claim(doc_path, pattern, actual, "components", errors)


def check_theme_count(errors: list) -> None:
    print("\n[Themes]")
    actual = count_themes()
    for doc_path, pattern in [
        (REPO_ROOT / "CONTEXT.md", r"(\d+)\s+themes"),
        (REPO_ROOT / "docs" / "ARCHITECTURE.md", r"\*\*(\d+)\s+themes\*\*"),
    ]:
        _check_doc_claim(doc_path, pattern, actual, "themes", errors)


def check_agent_count(errors: list) -> None:
    print("\n[Agents]")
    actual = count_agents()
    for doc_path, pattern in [
        (REPO_ROOT / "CONTEXT.md", r"pipeline de\s+(\d+)\s+(?:paso|agente)"),
        (REPO_ROOT / "docs" / "ARCHITECTURE.md", r"(\d+)-step"),
    ]:
        _check_doc_claim(doc_path, pattern, actual, "agents", errors)


def check_test_count(errors: list) -> None:
    print("\n[Tests]")
    actual = count_tests()
    for doc_path, pattern in [
        (REPO_ROOT / "CONTEXT.md", r"(\d+)\s+tests\s+pasando"),
    ]:
        _check_doc_claim(doc_path, pattern, actual, "tests", errors)


def check_required_files(errors: list) -> None:
    print("\n[Required files]")
    required = [
        "START_HERE.md", "VISION.md", "CONTEXT.md", "README.md",
        "docs/ARCHITECTURE.md", "docs/AGENTS.md", "docs/ROADMAP.md",
        "docs/TODO.md", "docs/DECISIONS.md", "docs/SESSION_LOG.md",
        ".ai/DEVELOPER_GUIDE.md",
        "core/orchestrator.py", "core/execution_engine.py",
        "core/workspace_context.py", "core/workspace_manager.py",
        "core/file_manager.py", "core/agent_registry.py",
        "core/pipeline_loader.py", "core/schema_validator.py",
        "core/errors.py", "core/mock_registry.py", "core/template_validator.py",
        "config/pipeline_definition.yaml",
        "config/platform_capabilities.json",
        "agents/solution_architect_agent.py",
        "agents/site_blueprint_agent.py",
        "schemas/solution_profile.schema.json",
        "schemas/site_blueprint.schema.json",
        "core/visual_identity_resolver.py",
        "tools/verify_docs.py", "tools/verify_workspace.py", "tools/find_legacy_paths.py",
        "run_tests.py",
    ]
    missing = [r for r in required if not (REPO_ROOT / r).exists()]
    if missing:
        for m in missing:
            _err(f"Missing required file: {m}")
            errors.append(f"Missing file: {m}")
    else:
        _ok(f"All {len(required)} required files present")


def check_mock_coverage(errors: list) -> None:
    print("\n[Mock coverage]")
    industries = ["fitness", "restaurant", "lawyer", "medical", "startup", "corporate"]
    artifacts = ["project.json", "functional_spec.json", "layout.json", "branding.json", "content.json", "solution_profile.json"]
    mocks_dir = REPO_ROOT / "mocks"

    if not mocks_dir.exists():
        _err("mocks/ directory missing")
        errors.append("mocks/ directory missing")
        return

    for industry in industries:
        for artifact in artifacts:
            path = mocks_dir / industry / artifact
            if not path.exists():
                _warn(f"Missing mock: mocks/{industry}/{artifact}")
            else:
                _ok(f"mocks/{industry}/{artifact}")


def check_agents_version(errors: list) -> None:
    print("\n[AGENTS.md version]")
    agents_doc = REPO_ROOT / "docs" / "AGENTS.md"
    if not agents_doc.exists():
        return
    text = agents_doc.read_text(encoding="utf-8")
    actual_version = get_actual_version()
    if actual_version in text:
        _ok(f"docs/AGENTS.md references current version {actual_version}")
    else:
        _warn(f"docs/AGENTS.md may reference an older version (current: {actual_version})")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> int:
    print("=" * 60)
    print("  AI Web Factory — Documentation Health Check")
    print("=" * 60)

    errors: list[str] = []

    check_version_consistency(errors)
    check_component_count(errors)
    check_theme_count(errors)
    check_agent_count(errors)
    check_test_count(errors)
    check_required_files(errors)
    check_mock_coverage(errors)
    check_agents_version(errors)

    print("\n" + "=" * 60)
    if errors:
        print(f"\n{_RED}RESULT: {len(errors)} error(s) found.{_RESET}\n")
        for e in errors:
            print(f"  - {e}")
        return 1
    else:
        print(f"\n{_GREEN}RESULT: All checks passed.{_RESET}\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
