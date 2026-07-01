from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from core.workspace_context import WorkspaceContext


class WorkspaceManager:
    def __init__(self, base_path: Optional[Path] = None) -> None:
        self.base_path = base_path or (Path.cwd() / "workspaces")

    # -- CRUD -----------------------------------------------------------------

    def exists(self, name: str) -> bool:
        return (self.base_path / name).is_dir()

    def list_workspaces(self) -> list[str]:
        if not self.base_path.exists():
            return []
        return sorted(
            d.name
            for d in self.base_path.iterdir()
            if d.is_dir() and (d / "workspace.json").exists()
        )

    def create(self, name: str) -> WorkspaceContext:
        ctx = WorkspaceContext(
            workspace_name=name,
            workspace_root=self.base_path / name,
        )
        ctx.ensure_dirs()
        self._write_metadata(ctx, created=True)
        print(f"  [Workspace] Created workspace '{name}' at {ctx.workspace_root}")
        return ctx

    def open(self, name: str) -> WorkspaceContext:
        workspace_root = self.base_path / name
        if not workspace_root.is_dir():
            raise FileNotFoundError(
                f"Workspace '{name}' not found at {workspace_root}"
            )
        ctx = WorkspaceContext(workspace_name=name, workspace_root=workspace_root)
        ctx.ensure_dirs()
        return ctx

    def load_or_create(self, name: str) -> WorkspaceContext:
        if self.exists(name):
            return self.open(name)
        return self.create(name)

    def validate(self, name: str) -> bool:
        root = self.base_path / name
        if not root.is_dir():
            return False
        metadata_path = root / "workspace.json"
        if not metadata_path.exists():
            return False
        try:
            data = json.loads(metadata_path.read_text(encoding="utf-8"))
            return "workspace" in data and "created_at" in data
        except Exception:
            return False

    # -- Execution run IDs ----------------------------------------------------

    def get_next_run_id(self, ctx: WorkspaceContext) -> str:
        existing: list[int] = []
        if ctx.executions_path.exists():
            for d in ctx.executions_path.iterdir():
                if d.is_dir() and d.name.startswith("run-"):
                    try:
                        existing.append(int(d.name[4:]))
                    except ValueError:
                        pass
        num = (max(existing) + 1) if existing else 1
        return f"run-{num:04d}"

    # -- Workspace metadata ---------------------------------------------------

    def _write_metadata(self, ctx: WorkspaceContext, created: bool = False) -> None:
        now = datetime.now(timezone.utc).isoformat()
        existing: dict = {}
        if ctx.metadata_path.exists():
            try:
                existing = json.loads(ctx.metadata_path.read_text(encoding="utf-8"))
            except Exception:
                pass

        metadata = {
            "workspace": ctx.workspace_name,
            "created_at": now if created else existing.get("created_at", now),
            "updated_at": now,
            "last_execution": existing.get("last_execution"),
            "executions_count": existing.get("executions_count", 0),
            "status": "ready",
            "default_builder": "html",
        }
        ctx.metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def update_metadata_after_run(self, ctx: WorkspaceContext, run_id: str) -> None:
        existing: dict = {}
        if ctx.metadata_path.exists():
            try:
                existing = json.loads(ctx.metadata_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        existing["updated_at"] = datetime.now(timezone.utc).isoformat()
        existing["last_execution"] = run_id
        existing["executions_count"] = existing.get("executions_count", 0) + 1
        ctx.metadata_path.write_text(
            json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # -- Execution snapshot ---------------------------------------------------

    def snapshot_execution(self, ctx: WorkspaceContext, pipeline_result: dict) -> None:
        exec_path = ctx.current_execution_path
        if exec_path is None:
            return

        if ctx.artifacts_path.exists():
            shutil.copytree(
                ctx.artifacts_path,
                exec_path / "artifacts",
                dirs_exist_ok=True,
            )

        if ctx.site_output_path.exists():
            shutil.copytree(
                ctx.site_output_path,
                exec_path / "output" / "site",
                dirs_exist_ok=True,
            )

        execution_data = {
            "run_id": ctx._current_run_id,
            "workspace": ctx.workspace_name,
            "started_at": pipeline_result.get("started_at"),
            "finished_at": pipeline_result.get("finished_at"),
            "duration_seconds": pipeline_result.get("duration_seconds"),
            "status": pipeline_result.get("status"),
            "pipeline_name": pipeline_result.get("pipeline_name"),
            "pipeline_version": pipeline_result.get("pipeline_version"),
            "qa_passed": pipeline_result.get("qa_passed"),
            "failed_step": pipeline_result.get("failed_step"),
            "warnings": pipeline_result.get("warnings", []),
        }
        (exec_path / "execution.json").write_text(
            json.dumps(execution_data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # -- Legacy migration -----------------------------------------------------

    def migrate_from_legacy(self, ctx: WorkspaceContext) -> None:
        if not ctx.brief_path.exists():
            for legacy_path in [Path("input/brief.md"), Path("input/brief.txt")]:
                if legacy_path.exists():
                    ctx.brief_path.write_text(
                        legacy_path.read_text(encoding="utf-8"), encoding="utf-8"
                    )
                    print(f"  [Workspace] Migrated {legacy_path} -> {ctx.brief_path}")
                    break

        legacy_assets = Path("input/assets")
        if legacy_assets.exists():
            workspace_has_assets = any(
                True for f in ctx.assets_path.rglob("*") if f.is_file()
            )
            if not workspace_has_assets:
                for item in legacy_assets.rglob("*"):
                    if item.is_file():
                        dest = ctx.assets_path / item.relative_to(legacy_assets)
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, dest)
                print(f"  [Workspace] Migrated {legacy_assets} -> {ctx.assets_path}")

    # -- References, Notes, Brand indexing ------------------------------------

    def index_workspace(self, ctx: WorkspaceContext) -> None:
        self._index_references(ctx)
        self._index_notes(ctx)
        self._index_brand(ctx)

    def _index_references(self, ctx: WorkspaceContext) -> None:
        refs: list[dict] = []
        if ctx.references_path.exists():
            for f in sorted(ctx.references_path.rglob("*")):
                if f.is_file():
                    refs.append({
                        "filename": f.name,
                        "path": str(f.relative_to(ctx.workspace_root)).replace("\\", "/"),
                        "extension": f.suffix.lower(),
                        "type": self._classify_file_type(f),
                    })
        (ctx.artifacts_path / "references.json").write_text(
            json.dumps({"references": refs, "count": len(refs)}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _index_notes(self, ctx: WorkspaceContext) -> None:
        notes: list[dict] = []
        if ctx.notes_path.exists():
            for f in sorted(ctx.notes_path.rglob("*")):
                if f.is_file() and f.suffix.lower() in (".md", ".txt"):
                    notes.append({
                        "filename": f.name,
                        "path": str(f.relative_to(ctx.workspace_root)).replace("\\", "/"),
                        "extension": f.suffix.lower(),
                        "size_bytes": f.stat().st_size,
                    })
        (ctx.artifacts_path / "notes_index.json").write_text(
            json.dumps({"notes": notes, "count": len(notes)}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _index_brand(self, ctx: WorkspaceContext) -> None:
        brand_files: list[dict] = []
        if ctx.brand_path.exists():
            for f in sorted(ctx.brand_path.rglob("*")):
                if f.is_file():
                    brand_files.append({
                        "filename": f.name,
                        "path": str(f.relative_to(ctx.workspace_root)).replace("\\", "/"),
                        "extension": f.suffix.lower(),
                        "type": self._classify_brand_type(f),
                        "size_bytes": f.stat().st_size,
                    })
        (ctx.artifacts_path / "brand_assets.json").write_text(
            json.dumps({"brand_assets": brand_files, "count": len(brand_files)}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _classify_file_type(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return "document"
        if suffix in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
            return "image"
        if suffix in (".mp4", ".mov", ".avi"):
            return "video"
        if suffix in (".md", ".txt", ".docx", ".doc"):
            return "text"
        return "other"

    def _classify_brand_type(self, path: Path) -> str:
        name = path.stem.lower()
        suffix = path.suffix.lower()
        if any(kw in name for kw in ("logo", "brand", "marca")):
            return "logo"
        if any(kw in name for kw in ("palette", "color", "paleta")):
            return "palette"
        if suffix in (".ttf", ".otf", ".woff", ".woff2"):
            return "font"
        if any(kw in name for kw in ("manual", "guide", "guia")):
            return "brand_manual"
        return "other"
