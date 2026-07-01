"""
Agent Registry — maps agent names to agent classes.

The Execution Engine resolves agents through this registry only.
It never imports agents directly.

To register a custom agent: `agent_registry.register("MyAgent", MyAgentClass)`.
For tests, patch `_REGISTRY` with `monkeypatch.setitem(_REGISTRY, "AgentName", MockClass)`.
"""

from core.errors import ConfigurationError


_REGISTRY: dict[str, type] = {}


def register(name: str, agent_class: type) -> None:
    """Register an agent class under the given name."""
    _REGISTRY[name] = agent_class


def resolve(name: str) -> type:
    """Return the agent class for *name*, or raise ConfigurationError if unknown."""
    if name not in _REGISTRY:
        raise ConfigurationError(f"Unknown agent: '{name}'")
    return _REGISTRY[name]


def registered_names() -> list[str]:
    """Return a sorted list of all registered agent names."""
    return sorted(_REGISTRY.keys())


# ---------------------------------------------------------------------------
# Built-in agent registrations
# ---------------------------------------------------------------------------

from agents.brief_translator_agent import BriefTranslatorAgent
from agents.business_profile_agent import BusinessProfileAgent
from agents.assets_agent import AssetsAgent
from agents.solution_architect_agent import SolutionArchitectAgent
from agents.site_blueprint_agent import SiteBlueprintAgent
from agents.functional_analyst_agent import FunctionalAnalystAgent
from agents.ux_structure_agent import UXStructureAgent
from agents.branding_agent import BrandingAgent
from agents.copy_agent import CopyAgent
from agents.page_spec_agent import PageSpecAgent
from agents.art_director_agent import ArtDirectorAgent
from agents.frontend_builder_agent import FrontendBuilderAgent
from agents.qa_agent import QAAgent

register("BriefTranslatorAgent", BriefTranslatorAgent)
register("BusinessProfileAgent", BusinessProfileAgent)
register("AssetsAgent", AssetsAgent)
register("SolutionArchitectAgent", SolutionArchitectAgent)
register("SiteBlueprintAgent", SiteBlueprintAgent)
register("FunctionalAnalystAgent", FunctionalAnalystAgent)
register("UXStructureAgent", UXStructureAgent)
register("BrandingAgent", BrandingAgent)
register("CopyAgent", CopyAgent)
register("PageSpecAgent", PageSpecAgent)
register("ArtDirectorAgent", ArtDirectorAgent)
register("FrontendBuilderAgent", FrontendBuilderAgent)
register("QAAgent", QAAgent)
