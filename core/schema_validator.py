from pathlib import Path
import json
from json import JSONDecodeError

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from core.errors import ArtifactValidationError  # noqa: F401 — re-exported for backward compatibility


SCHEMAS_DIR = Path("schemas")


def schema_name_for_artifact(artifact_name: str) -> str:
    return artifact_name.replace(".json", ".schema.json")


def load_schema(artifact_name: str) -> dict:
    schema_path = SCHEMAS_DIR / schema_name_for_artifact(artifact_name)
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found for {artifact_name}: {schema_path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_artifact_data(data: dict, artifact_name: str, producer: str = "unknown") -> None:
    try:
        schema = load_schema(artifact_name)
    except FileNotFoundError as exc:
        raise ArtifactValidationError(
            artifact_name=artifact_name,
            producer=producer,
            field_path="$",
            reason=str(exc),
        ) from exc
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda error: list(error.path))
    if errors:
        error = errors[0]
        raise ArtifactValidationError(
            artifact_name=artifact_name,
            producer=producer,
            field_path=format_error_path(error),
            reason=error.message,
        )


def validate_artifact_file(path: str | Path, producer: str = "unknown") -> None:
    artifact_path = Path(path)
    if not artifact_path.exists():
        raise ArtifactValidationError(
            artifact_name=artifact_path.name,
            producer=producer,
            field_path="$",
            reason=f"Artifact file not found: {artifact_path}",
        )
    try:
        data = json.loads(artifact_path.read_text(encoding="utf-8"))
    except JSONDecodeError as exc:
        raise ArtifactValidationError(
            artifact_name=artifact_path.name,
            producer=producer,
            field_path="$",
            reason=f"Invalid JSON: {exc.msg}",
        ) from exc
    validate_artifact_data(data, artifact_path.name, producer)


def format_error_path(error: ValidationError) -> str:
    parts = [str(part) for part in error.absolute_path]
    return ".".join(parts) if parts else "$"
