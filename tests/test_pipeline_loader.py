"""
Tests for core/pipeline_loader.py — Phase 2.9.

Validates that:
- Valid YAML with required fields loads correctly.
- Missing required keys raise ConfigurationError.
- Duplicate step IDs raise ConfigurationError.
- Unknown depends_on references raise ConfigurationError.
- Dependency cycles raise ConfigurationError.
- Invalid YAML syntax raises ConfigurationError.
- enabled=false steps are excluded from enabled_steps.
- requires and produces lists are parsed correctly.
- File not found raises ConfigurationError.
"""
import pytest

from core.errors import ConfigurationError
from core.pipeline_loader import PipelineDefinition, PipelineLoader, StepDefinition


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

MINIMAL_VALID_YAML = """
name: test_pipeline
version: "1.0"
steps:
  - id: step_a
    agent: AgentA
    enabled: true
"""

TWO_STEP_YAML = """
name: two_step
version: "2.0"
steps:
  - id: step_a
    agent: AgentA
  - id: step_b
    agent: AgentB
    depends_on:
      - step_a
    requires:
      - a_output.json
    produces:
      - b_output.json
"""


def load(yaml_text: str) -> PipelineDefinition:
    return PipelineLoader().load_from_string(yaml_text)


# ---------------------------------------------------------------------------
# Success cases
# ---------------------------------------------------------------------------

def test_valid_yaml_loads_name_and_version():
    pipeline = load(MINIMAL_VALID_YAML)
    assert pipeline.name == "test_pipeline"
    assert pipeline.version == "1.0"


def test_valid_yaml_loads_steps():
    pipeline = load(MINIMAL_VALID_YAML)
    assert len(pipeline.steps) == 1
    step = pipeline.steps[0]
    assert step.id == "step_a"
    assert step.agent == "AgentA"
    assert step.enabled is True


def test_version_always_returned_as_string():
    # Unquoted 1.0 is parsed as float in YAML — loader must coerce to str.
    pipeline = load("name: p\nversion: 1.0\nsteps:\n  - id: a\n    agent: A")
    assert pipeline.version == "1.0"
    assert isinstance(pipeline.version, str)


def test_depends_on_and_artifacts_parsed():
    pipeline = load(TWO_STEP_YAML)
    assert len(pipeline.steps) == 2
    step_b = pipeline.steps[1]
    assert step_b.depends_on == ["step_a"]
    assert step_b.requires == ["a_output.json"]
    assert step_b.produces == ["b_output.json"]


def test_enabled_false_excluded_from_enabled_steps():
    yaml_text = """
name: p
version: "1.0"
steps:
  - id: a
    agent: A
    enabled: true
  - id: b
    agent: B
    enabled: false
  - id: c
    agent: C
    enabled: true
"""
    pipeline = load(yaml_text)
    assert len(pipeline.steps) == 3
    enabled = pipeline.enabled_steps
    assert len(enabled) == 2
    assert all(s.id != "b" for s in enabled)


def test_enabled_defaults_to_true_when_omitted():
    pipeline = load(MINIMAL_VALID_YAML)
    assert pipeline.steps[0].enabled is True


def test_requires_and_produces_default_to_empty_list():
    pipeline = load(MINIMAL_VALID_YAML)
    step = pipeline.steps[0]
    assert step.requires == []
    assert step.produces == []


# ---------------------------------------------------------------------------
# Validation failures
# ---------------------------------------------------------------------------

def test_missing_name_raises():
    with pytest.raises(ConfigurationError, match="name"):
        load("version: '1.0'\nsteps:\n  - id: a\n    agent: A")


def test_missing_version_raises():
    with pytest.raises(ConfigurationError, match="version"):
        load("name: p\nsteps:\n  - id: a\n    agent: A")


def test_missing_steps_raises():
    with pytest.raises(ConfigurationError, match="steps"):
        load("name: p\nversion: '1.0'")


def test_empty_steps_list_raises():
    with pytest.raises(ConfigurationError):
        load("name: p\nversion: '1.0'\nsteps: []")


def test_step_missing_id_raises():
    with pytest.raises(ConfigurationError, match="id"):
        load("name: p\nversion: '1.0'\nsteps:\n  - agent: A")


def test_step_missing_agent_raises():
    with pytest.raises(ConfigurationError, match="agent"):
        load("name: p\nversion: '1.0'\nsteps:\n  - id: a")


def test_duplicate_step_id_raises():
    yaml_text = """
name: p
version: "1.0"
steps:
  - id: same
    agent: A
  - id: same
    agent: B
"""
    with pytest.raises(ConfigurationError, match="Duplicate"):
        load(yaml_text)


def test_unknown_depends_on_raises():
    yaml_text = """
name: p
version: "1.0"
steps:
  - id: a
    agent: A
    depends_on:
      - nonexistent
"""
    with pytest.raises(ConfigurationError, match="nonexistent"):
        load(yaml_text)


def test_cycle_detection_two_steps():
    yaml_text = """
name: p
version: "1.0"
steps:
  - id: a
    agent: A
    depends_on:
      - b
  - id: b
    agent: B
    depends_on:
      - a
"""
    with pytest.raises(ConfigurationError, match="cycle"):
        load(yaml_text)


def test_invalid_yaml_syntax_raises():
    with pytest.raises(ConfigurationError):
        load("{invalid: yaml: [}")


def test_non_mapping_yaml_raises():
    with pytest.raises(ConfigurationError):
        load("- just\n- a\n- list")


def test_file_not_found_raises(tmp_path):
    with pytest.raises(ConfigurationError, match="not found"):
        PipelineLoader().load(tmp_path / "nonexistent.yaml")
