from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

_active: Optional["WorkspaceContext"] = None


def set_active_workspace(ctx: "WorkspaceContext") -> None:
    global _active
    _active = ctx


def get_active_workspace() -> "WorkspaceContext":
    if _active is None:
        raise RuntimeError("No active workspace — call set_active_workspace() first.")
    return _active


def clear_active_workspace() -> None:
    global _active
    _active = None


@dataclass
class WorkspaceContext:
    workspace_name: str
    workspace_root: Path
    _current_run_id: str = field(default="", init=False, repr=False)

    # -- Brief and raw input --------------------------------------------------

    @property
    def brief_path(self) -> Path:
        return self.workspace_root / "brief.md"

    # -- Client input directories ---------------------------------------------

    @property
    def assets_path(self) -> Path:
        return self.workspace_root / "assets"

    @property
    def references_path(self) -> Path:
        return self.workspace_root / "references"

    @property
    def notes_path(self) -> Path:
        return self.workspace_root / "notes"

    @property
    def brand_path(self) -> Path:
        return self.workspace_root / "brand"

    # -- Pipeline output directories ------------------------------------------

    @property
    def artifacts_path(self) -> Path:
        return self.workspace_root / "artifacts"

    @property
    def output_path(self) -> Path:
        return self.workspace_root / "output"

    @property
    def site_output_path(self) -> Path:
        return self.workspace_root / "output" / "site"

    # -- Workspace metadata ---------------------------------------------------

    @property
    def metadata_path(self) -> Path:
        return self.workspace_root / "workspace.json"

    # -- Execution tracking ---------------------------------------------------

    @property
    def executions_path(self) -> Path:
        return self.workspace_root / "executions"

    @property
    def current_execution_path(self) -> Optional[Path]:
        if not self._current_run_id:
            return None
        return self.executions_path / self._current_run_id

    @property
    def logs_path(self) -> Path:
        if self._current_run_id:
            return self.executions_path / self._current_run_id / "logs"
        return self.workspace_root / "logs"

    def start_execution(self, run_id: str) -> None:
        self._current_run_id = run_id
        (self.executions_path / run_id / "logs").mkdir(parents=True, exist_ok=True)
        (self.executions_path / run_id / "artifacts").mkdir(parents=True, exist_ok=True)
        (self.executions_path / run_id / "output" / "site").mkdir(parents=True, exist_ok=True)

    def ensure_dirs(self) -> None:
        for directory in [
            self.artifacts_path,
            self.site_output_path,
            self.assets_path / "gallery",
            self.assets_path / "team",
            self.references_path,
            self.notes_path,
            self.brand_path,
            self.executions_path,
        ]:
            directory.mkdir(parents=True, exist_ok=True)
