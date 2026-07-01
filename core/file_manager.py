import json
from pathlib import Path

ARTIFACTS_DIR = Path("output/artifacts")
SITE_DIR = Path("output/site")


def _get_artifacts_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().artifacts_path
    except Exception:
        return ARTIFACTS_DIR


def _get_site_dir() -> Path:
    try:
        from core.workspace_context import get_active_workspace
        return get_active_workspace().site_output_path
    except Exception:
        return SITE_DIR


def ensure_dirs():
    try:
        from core.workspace_context import get_active_workspace
        get_active_workspace().ensure_dirs()
        return
    except Exception:
        pass
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DIR.mkdir(parents=True, exist_ok=True)


def save_artifact(name: str, data: dict):
    artifacts_dir = _get_artifacts_dir()
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    path = artifacts_dir / name
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  [FileManager] Saved artifact: {path}")


def load_artifact(name: str) -> dict:
    path = _get_artifacts_dir() / name
    return json.loads(path.read_text(encoding="utf-8"))


def save_site_file(filename: str, content: str):
    site_dir = _get_site_dir()
    site_dir.mkdir(parents=True, exist_ok=True)
    path = site_dir / filename
    path.write_text(content, encoding="utf-8")
    print(f"  [FileManager] Saved site file: {path}")


def read_brief() -> str:
    try:
        from core.workspace_context import get_active_workspace
        ctx = get_active_workspace()
        for p in [ctx.brief_path, ctx.workspace_root / "brief.txt"]:
            if p.exists():
                return p.read_text(encoding="utf-8").strip()
    except Exception:
        pass
    brief_md = Path("input/brief.md")
    if brief_md.exists():
        return brief_md.read_text(encoding="utf-8").strip()
    return Path("input/brief.txt").read_text(encoding="utf-8").strip()
