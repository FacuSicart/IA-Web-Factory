"""
Typed exceptions for AI Web Factory pipeline.

All pipeline-level exceptions are defined here so callers can import
from a single location without knowing which internal module raised them.
"""


class PipelineError(Exception):
    """Pipeline stopped because a mandatory step failed."""

    def __init__(self, step_id: str, agent: str, reason: str):
        self.step_id = step_id
        self.agent = agent
        self.reason = reason
        super().__init__(f"Pipeline failed at step '{step_id}' ({agent}): {reason}")


class AgentExecutionError(Exception):
    """An agent's run() raised an unexpected exception."""

    def __init__(self, agent: str, original: Exception):
        self.agent = agent
        self.original = original
        super().__init__(f"Agent '{agent}' raised {type(original).__name__}: {original}")


class ArtifactValidationError(Exception):
    """An artifact does not satisfy its JSON Schema contract."""

    def __init__(self, artifact_name: str, producer: str, field_path: str, reason: str):
        self.artifact_name = artifact_name
        self.producer = producer
        self.field_path = field_path
        self.reason = reason
        super().__init__(
            f"Artifact validation failed after {producer}: {artifact_name} "
            f"at {field_path}: {reason}"
        )


class MissingArtifactError(Exception):
    """A required input artifact does not exist before an agent runs."""

    def __init__(self, artifact_name: str, required_by: str):
        self.artifact_name = artifact_name
        self.required_by = required_by
        super().__init__(
            f"Required artifact '{artifact_name}' is missing (needed by {required_by})"
        )


class ConfigurationError(Exception):
    """Configuration is invalid or missing."""

    def __init__(self, message: str):
        super().__init__(f"Configuration error: {message}")


class ComponentValidationError(Exception):
    """Component data does not satisfy its schema.json contract."""

    def __init__(self, component: str, field: str, reason: str):
        self.component = component
        self.field = field
        self.reason = reason
        super().__init__(
            f"Component data validation failed for '{component}': field '{field}' — {reason}"
        )


class TemplateBuildError(Exception):
    """One or more component templates failed pre-render validation."""

    def __init__(self, issues: list) -> None:
        self.issues = issues
        details = "\n".join(f"  {i.component}: {i.message}" for i in issues)
        super().__init__(f"Template pre-render validation failed:\n{details}")
