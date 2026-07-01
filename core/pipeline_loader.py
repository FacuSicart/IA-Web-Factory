"""
Pipeline Loader — reads and validates pipeline YAML definition files.

Validates:
- Required top-level keys (name, version, steps).
- Each step has id and agent.
- Step IDs are unique.
- depends_on references existing step IDs.
- No dependency cycles.

Does not validate agent registration — that is the Engine's responsibility.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from core.errors import ConfigurationError


@dataclass
class StepDefinition:
    id: str
    agent: str
    enabled: bool = True
    depends_on: list[str] = field(default_factory=list)
    requires: list[str] = field(default_factory=list)
    produces: list[str] = field(default_factory=list)


@dataclass
class PipelineDefinition:
    name: str
    version: str
    steps: list[StepDefinition]

    @property
    def enabled_steps(self) -> list[StepDefinition]:
        return [s for s in self.steps if s.enabled]


class PipelineLoader:

    def load(self, path: str | Path) -> PipelineDefinition:
        """Load a pipeline definition from a YAML file path."""
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"Pipeline definition not found: {path}")
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ConfigurationError(f"Invalid YAML in '{path}': {exc}") from exc
        return self._parse(raw)

    def load_from_string(self, yaml_text: str) -> PipelineDefinition:
        """Load a pipeline definition from a YAML string (useful in tests)."""
        try:
            raw = yaml.safe_load(yaml_text)
        except yaml.YAMLError as exc:
            raise ConfigurationError(f"Invalid YAML: {exc}") from exc
        return self._parse(raw)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse(self, raw: object) -> PipelineDefinition:
        if not isinstance(raw, dict):
            raise ConfigurationError("Pipeline definition must be a YAML mapping.")
        self._validate(raw)
        return self._build(raw)

    def _validate(self, raw: dict) -> None:
        for key in ("name", "version", "steps"):
            if key not in raw:
                raise ConfigurationError(
                    f"Pipeline definition missing required key: '{key}'"
                )

        steps = raw["steps"]
        if not isinstance(steps, list) or len(steps) == 0:
            raise ConfigurationError("Pipeline 'steps' must be a non-empty list.")

        ids: set[str] = set()
        for i, step in enumerate(steps):
            if not isinstance(step, dict):
                raise ConfigurationError(f"Step {i} must be a YAML mapping.")
            for key in ("id", "agent"):
                if key not in step:
                    raise ConfigurationError(
                        f"Step {i} missing required key: '{key}'"
                    )
            step_id = step["id"]
            if step_id in ids:
                raise ConfigurationError(f"Duplicate step id: '{step_id}'")
            ids.add(step_id)

        for step in steps:
            for dep in step.get("depends_on", []):
                if dep not in ids:
                    raise ConfigurationError(
                        f"Step '{step['id']}' depends_on unknown step: '{dep}'"
                    )

        if self._has_cycle(steps):
            raise ConfigurationError(
                "Pipeline definition contains a dependency cycle."
            )

    def _has_cycle(self, steps: list[dict]) -> bool:
        graph: dict[str, list[str]] = {
            s["id"]: list(s.get("depends_on", [])) for s in steps
        }
        visited: set[str] = set()
        rec_stack: set[str] = set()

        def dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            rec_stack.discard(node)
            return False

        for step_id in graph:
            if step_id not in visited:
                if dfs(step_id):
                    return True
        return False

    def _build(self, raw: dict) -> PipelineDefinition:
        steps = [
            StepDefinition(
                id=s["id"],
                agent=s["agent"],
                enabled=bool(s.get("enabled", True)),
                depends_on=list(s.get("depends_on", [])),
                requires=list(s.get("requires", [])),
                produces=list(s.get("produces", [])),
            )
            for s in raw["steps"]
        ]
        return PipelineDefinition(
            name=str(raw["name"]),
            version=str(raw["version"]),
            steps=steps,
        )
