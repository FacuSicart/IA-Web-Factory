"""
Tests for core/agent_registry.py — Phase 2.9.

Validates that:
- All built-in agents are registered at import time.
- resolve() returns the correct class.
- resolve() raises ConfigurationError for unknown agent names.
- Custom agents can be registered and resolved.
"""
import pytest

from core.agent_registry import _REGISTRY, register, registered_names, resolve
from core.errors import ConfigurationError


_BUILTIN_AGENTS = [
    "BriefTranslatorAgent",
    "BusinessProfileAgent",
    "AssetsAgent",
    "SolutionArchitectAgent",
    "SiteBlueprintAgent",
    "FunctionalAnalystAgent",
    "UXStructureAgent",
    "BrandingAgent",
    "CopyAgent",
    "PageSpecAgent",
    "FrontendBuilderAgent",
    "QAAgent",
]


def test_all_builtin_agents_are_registered():
    names = registered_names()
    for expected in _BUILTIN_AGENTS:
        assert expected in names, f"Built-in agent not registered: {expected}"


def test_registered_names_returns_sorted_list():
    names = registered_names()
    assert names == sorted(names)


def test_resolve_returns_correct_class():
    from agents.brief_translator_agent import BriefTranslatorAgent as Real
    assert resolve("BriefTranslatorAgent") is Real


def test_resolve_all_builtins_are_callable():
    for name in _BUILTIN_AGENTS:
        cls = resolve(name)
        assert callable(cls), f"Resolved class for '{name}' is not callable"
        assert hasattr(cls, "run"), f"Agent class '{name}' has no run() method"


def test_resolve_unknown_agent_raises_configuration_error():
    with pytest.raises(ConfigurationError, match="Unknown agent"):
        resolve("NonExistentAgent_xyz")


def test_register_and_resolve_custom_agent(monkeypatch):
    class CustomTestAgent:
        def run(self):
            return {}

    monkeypatch.setitem(_REGISTRY, "CustomTestAgent_xyz", CustomTestAgent)
    assert resolve("CustomTestAgent_xyz") is CustomTestAgent
