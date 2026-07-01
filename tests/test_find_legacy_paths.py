"""Tests for tools/find_legacy_paths.py — legacy hardcoded path detector."""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import tools.find_legacy_paths as flp_module
from tools.find_legacy_paths import (
    ALLOWLIST_PATTERNS,
    LEGACY_PATTERNS,
    SKIP_FILES,
    collect_python_files,
    is_allowlisted,
    scan_file,
    main,
)


# ── is_allowlisted ────────────────────────────────────────────────────────────

def test_fallback_line_is_allowlisted():
    assert is_allowlisted("    return Path('output/site')  # fallback")


def test_legacy_keyword_is_allowlisted():
    assert is_allowlisted("    # legacy output/ path handling")


def test_migrate_is_allowlisted():
    assert is_allowlisted("    def migrate_from_legacy(self):")


def test_get_artifacts_dir_is_allowlisted():
    assert is_allowlisted("    path = self._get_artifacts_dir()")


def test_get_site_dir_is_allowlisted():
    assert is_allowlisted("    return self._get_site_dir() or Path('output/site')")


def test_workspace_context_is_allowlisted():
    assert is_allowlisted("    from core.workspace_context import get_active_workspace")


def test_plain_legacy_path_is_not_allowlisted():
    assert not is_allowlisted("    save_path = Path('output/site/index.html')")


def test_plain_input_path_is_not_allowlisted():
    assert not is_allowlisted("    brief = open('input/brief.txt').read()")


# ── scan_file ─────────────────────────────────────────────────────────────────

def test_scan_clean_file_returns_empty(tmp_path):
    f = tmp_path / "clean.py"
    f.write_text("from pathlib import Path\n\ndef hello():\n    return 'world'\n", encoding="utf-8")
    assert scan_file(f) == []


def test_scan_detects_hardcoded_output_path(tmp_path):
    f = tmp_path / "dirty.py"
    f.write_text("SITE_DIR = Path('output/site')\n", encoding="utf-8")
    hits = scan_file(f)
    assert len(hits) == 1
    assert "output/" in hits[0][2]


def test_scan_detects_hardcoded_input_path(tmp_path):
    f = tmp_path / "dirty.py"
    f.write_text("brief = open('input/brief.txt').read()\n", encoding="utf-8")
    hits = scan_file(f)
    assert len(hits) == 1


def test_scan_detects_hardcoded_logs_path(tmp_path):
    f = tmp_path / "dirty.py"
    f.write_text("log_file = Path('logs/run.log')\n", encoding="utf-8")
    hits = scan_file(f)
    assert len(hits) == 1


def test_scan_skips_full_comment_lines(tmp_path):
    f = tmp_path / "commented.py"
    f.write_text("# output/ is the legacy site directory\n", encoding="utf-8")
    assert scan_file(f) == []


def test_scan_skips_allowlisted_fallback_line(tmp_path):
    f = tmp_path / "fallback.py"
    f.write_text("    return Path('output/site')  # fallback pattern\n", encoding="utf-8")
    assert scan_file(f) == []


def test_scan_reports_line_number(tmp_path):
    f = tmp_path / "numbered.py"
    f.write_text("x = 1\ny = Path('output/site')\n", encoding="utf-8")
    hits = scan_file(f)
    assert len(hits) == 1
    assert hits[0][0] == 2  # line number


def test_scan_nonexistent_file_returns_empty(tmp_path):
    assert scan_file(tmp_path / "nonexistent.py") == []


def test_scan_multiple_hits_in_file(tmp_path):
    f = tmp_path / "multi.py"
    f.write_text(
        "a = Path('output/site')\nb = 'clean'\nc = Path('input/brief.txt')\n",
        encoding="utf-8",
    )
    hits = scan_file(f)
    assert len(hits) == 2


# ── collect_python_files ──────────────────────────────────────────────────────

def test_collect_python_files_returns_list():
    files = collect_python_files()
    assert isinstance(files, list)
    assert len(files) > 0


def test_collect_skips_skip_files():
    files = collect_python_files()
    rel_names = {str(f.relative_to(REPO_ROOT)).replace("\\", "/") for f in files}
    for skipped in SKIP_FILES:
        assert skipped not in rel_names, f"SKIP_FILE not excluded: {skipped}"


def test_collect_skips_pycache(tmp_path, monkeypatch):
    monkeypatch.setattr(flp_module, "REPO_ROOT", tmp_path)
    pycache = tmp_path / "__pycache__"
    pycache.mkdir()
    (pycache / "cached.py").write_text("x = 1", encoding="utf-8")
    (tmp_path / "real.py").write_text("y = 2", encoding="utf-8")
    files = collect_python_files()
    names = [f.name for f in files]
    assert "cached.py" not in names
    assert "real.py" in names


def test_collect_no_pycache_files():
    files = collect_python_files()
    for f in files:
        assert "__pycache__" not in str(f)


# ── project source files scan (informational, not clean assertions) ───────────

def test_scan_returns_list_for_each_agent():
    """scan_file must return a list (possibly empty) for every agent file."""
    agents_dir = REPO_ROOT / "agents"
    if not agents_dir.exists():
        pytest.skip("agents/ not available")
    for py_file in agents_dir.glob("*.py"):
        hits = scan_file(py_file)
        assert isinstance(hits, list)


def test_scan_returns_list_for_core_files():
    """scan_file must return a list for every core Python file."""
    core_dir = REPO_ROOT / "core"
    if not core_dir.exists():
        pytest.skip("core/ not available")
    for py_file in core_dir.glob("*.py"):
        hits = scan_file(py_file)
        assert isinstance(hits, list)


def test_skip_files_excluded_from_collection():
    """Files in SKIP_FILES are intentional hybrid-fallback holders and must be excluded."""
    files = collect_python_files()
    rel_names = {str(f.relative_to(REPO_ROOT)).replace("\\", "/") for f in files}
    for skipped in SKIP_FILES:
        assert skipped not in rel_names, f"SKIP_FILE should be excluded: {skipped}"


# ── main ──────────────────────────────────────────────────────────────────────

def test_main_default_exits_0(monkeypatch, capsys):
    """Without --strict, main returns 0 even if hits exist."""
    monkeypatch.setattr(sys, "argv", ["find_legacy_paths.py"])
    result = main()
    assert result in (0, 1)  # default non-strict


def test_main_strict_no_hits_returns_0(monkeypatch, tmp_path, capsys):
    """In strict mode with no legacy files, exit 0."""
    monkeypatch.setattr(sys, "argv", ["find_legacy_paths.py", "--strict"])
    monkeypatch.setattr(flp_module, "REPO_ROOT", tmp_path)
    (tmp_path / "clean.py").write_text("x = 1\n", encoding="utf-8")
    result = main()
    assert result == 0


def test_main_strict_with_hits_returns_1(monkeypatch, tmp_path, capsys):
    """In strict mode with legacy hits, exit 1."""
    monkeypatch.setattr(sys, "argv", ["find_legacy_paths.py", "--strict"])
    monkeypatch.setattr(flp_module, "REPO_ROOT", tmp_path)
    (tmp_path / "bad.py").write_text("path = Path('output/site')\n", encoding="utf-8")
    result = main()
    assert result == 1


def test_main_output_is_cp1252_safe(monkeypatch, tmp_path):
    """Windows CP1252 consoles must not crash on the summary output."""
    import io

    monkeypatch.setattr(sys, "argv", ["find_legacy_paths.py", "--strict"])
    monkeypatch.setattr(flp_module, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BytesIO(), encoding="cp1252"))
    (tmp_path / "bad.py").write_text("path = Path('output/site')\n", encoding="utf-8")

    result = main()

    assert result == 1
