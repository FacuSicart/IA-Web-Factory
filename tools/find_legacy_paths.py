#!/usr/bin/env python3
"""
tools/find_legacy_paths.py â€” Legacy path detector.

Scans Python source files for hardcoded legacy paths (input/, output/, logs/)
that should have been migrated to the Workspace Engine.

Reports file, line number, and matched text. Does NOT modify any files.

Usage:
    python tools/find_legacy_paths.py [--strict]

Exit codes:
    0 â€” no legacy paths found (or only warnings in non-strict mode)
    1 â€” legacy paths found
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_RED = "\033[91m"
_RESET = "\033[0m"

OK = f"{_GREEN}OK{_RESET}"
WARN = f"{_YELLOW}WARNING{_RESET}"
ERR = f"{_RED}LEGACY{_RESET}"


# Patterns for legacy hardcoded paths
LEGACY_PATTERNS = [
    (re.compile(r'["\']input/'), "hardcoded input/ path"),
    (re.compile(r'["\']output/'), "hardcoded output/ path"),
    (re.compile(r'["\']logs/'), "hardcoded logs/ path"),
    (re.compile(r'Path\(["\']input'), "Path('input/...') construction"),
    (re.compile(r'Path\(["\']output'), "Path('output/...') construction"),
    (re.compile(r'Path\(["\']logs'), "Path('logs/...') construction"),
    (re.compile(r'os\.path\.join.*["\']output'), "os.path.join with output/"),
    (re.compile(r'os\.path\.join.*["\']input'), "os.path.join with input/"),
    (re.compile(r'os\.path\.join.*["\']logs'), "os.path.join with logs/"),
]

# Lines containing these strings are expected to reference legacy paths
# because they implement fallback logic â€” not a problem.
ALLOWLIST_PATTERNS = [
    re.compile(r"fallback"),
    re.compile(r"legacy"),
    re.compile(r"migrate"),
    re.compile(r"_get_artifacts_dir"),
    re.compile(r"_get_site_dir"),
    re.compile(r"_get_logs_dir"),
    re.compile(r"workspace.*or"),
    re.compile(r"or.*output"),
    re.compile(r"hybrid"),
    re.compile(r"#.*output"),  # commented out references
    re.compile(r"workspace_context"),
    re.compile(r"get_active_workspace"),
]

# Files to skip entirely (they legitimately define legacy structure or test it)
SKIP_FILES = {
    "core/workspace_manager.py",   # defines migration logic
    "core/workspace_context.py",   # defines paths as workspace properties
    "core/file_manager.py",        # implements hybrid fallback pattern
    "core/execution_engine.py",    # implements hybrid fallback pattern
    "tools/find_legacy_paths.py",  # this file itself
}

# Directories to skip
SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules"}


def is_allowlisted(line: str) -> bool:
    return any(p.search(line) for p in ALLOWLIST_PATTERNS)


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    """Return list of (line_number, matched_text, reason) for legacy hits."""
    hits = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except Exception:
        return hits

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue  # skip full-comment lines
        if is_allowlisted(line):
            continue
        for pattern, reason in LEGACY_PATTERNS:
            if pattern.search(line):
                hits.append((lineno, line.rstrip(), reason))
                break  # one hit per line is enough

    return hits


def collect_python_files() -> list[Path]:
    files = []
    for py_file in REPO_ROOT.rglob("*.py"):
        # Skip excluded dirs
        parts = py_file.relative_to(REPO_ROOT).parts
        if any(d in SKIP_DIRS for d in parts):
            continue
        rel = str(py_file.relative_to(REPO_ROOT)).replace("\\", "/")
        if rel in SKIP_FILES:
            continue
        files.append(py_file)
    return sorted(files)


def main() -> int:
    strict = "--strict" in sys.argv

    print("=" * 60)
    print("  AI Web Factory - Legacy Path Detector")
    print("=" * 60)
    print(f"  Mode: {'strict (exit 1 on any hit)' if strict else 'report-only'}")
    print(f"  Scanning: {REPO_ROOT}")
    print()

    py_files = collect_python_files()
    print(f"  Scanning {len(py_files)} Python files...\n")

    all_hits: list[tuple[Path, int, str, str]] = []

    for path in py_files:
        hits = scan_file(path)
        if hits:
            rel = path.relative_to(REPO_ROOT)
            print(f"  {_YELLOW}{rel}{_RESET}")
            for lineno, line_text, reason in hits:
                print(f"    L{lineno:4d}  {_RED}[{reason}]{_RESET}")
                print(f"           {line_text[:100]}")
            all_hits.extend((path, lineno, line_text, reason) for lineno, line_text, reason in hits)
            print()

    print("=" * 60)

    if not all_hits:
        print(f"\n{_GREEN}RESULT: No legacy hardcoded paths found.{_RESET}\n")
        return 0

    print(f"\n{_YELLOW}RESULT: {len(all_hits)} legacy path reference(s) found in {len({h[0] for h in all_hits})} file(s).{_RESET}")
    print()
    print("  These should be migrated to use the Workspace Engine:")
    print("  - input/   -> workspace.artifacts_path / 'brief.md'")
    print("  - output/  -> workspace.site_output_path")
    print("  - logs/    -> workspace.logs_path")
    print("  OR keep in fallback blocks inside file_manager.py / execution_engine.py\n")

    return 1 if strict else 0


if __name__ == "__main__":
    sys.exit(main())

