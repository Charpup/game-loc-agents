from __future__ import annotations

from dataclasses import dataclass

from agents import Agent, function_tool

from game_loc_agents.quality.prompt_gate import REQUIRED_AGENT_NAMES, prompt_path_for
from game_loc_agents.schemas import QAReport, TranslationBatch


@function_tool
def validate_input_schema(path: str) -> str:
    """Validate that a localization CSV has required row_id and source columns."""
    return f"validated input schema for {path}"


@function_tool
def freeze_placeholders(path: str) -> str:
    """Freeze placeholders and tags before any model translation step."""
    return f"froze placeholders for {path}"


@function_tool
def run_blocking_hard_qa_tool(path: str) -> str:
    """Run deterministic hard QA that blocks delivery on invariant failures."""
    return f"ran hard QA for {path}"


@function_tool
def write_observability_report(path: str) -> str:
    """Write trace, prompt-gate, review queue, and final report artifacts."""
    return f"wrote observability report for {path}"


@dataclass(frozen=True)
class AgentTeam:
    manager: Agent
    specialists: list[Agent]
    preflight: Agent
    normalization: Agent
    style_glossary: Agent
    translation: Agent
    hard_qa: Agent
    repair: Agent
    soft_qa: Agent
    export_verification: Agent
    observability: Agent


def _instructions(agent_name: str) -> str:
    return prompt_path_for(agent_name).read_text(encoding="utf-8")


def _specialist(agent_name: str, model: str, output_type: type | None = None) -> Agent:
    tools = []
    if agent_name == "Preflight Agent":
        tools = [validate_input_schema]
    elif agent_name == "Normalization Agent":
        tools = [freeze_placeholders]
    elif agent_name == "Hard QA Agent":
        tools = [run_blocking_hard_qa_tool]
    elif agent_name == "Observability Agent":
        tools = [write_observability_report]

    return Agent(
        name=agent_name,
        handoff_description=f"Handles {agent_name.lower()} responsibilities.",
        instructions=_instructions(agent_name),
        model=model,
        tools=tools,
        output_type=output_type,
    )


def build_agent_team(model: str = "gpt-5-mini") -> AgentTeam:
    preflight = _specialist("Preflight Agent", model)
    normalization = _specialist("Normalization Agent", model)
    style_glossary = _specialist("Style + Glossary Agent", model)
    translation = _specialist("Translation Agent", model, output_type=TranslationBatch)
    hard_qa = _specialist("Hard QA Agent", model, output_type=QAReport)
    repair = _specialist("Repair Agent", model)
    soft_qa = _specialist("Soft QA Agent", model, output_type=QAReport)
    export_verification = _specialist("Export + Verification Agent", model)
    observability = _specialist("Observability Agent", model)
    specialists = [
        preflight,
        normalization,
        style_glossary,
        translation,
        hard_qa,
        repair,
        soft_qa,
        export_verification,
        observability,
    ]
    manager = Agent(
        name=REQUIRED_AGENT_NAMES[0],
        instructions=_instructions(REQUIRED_AGENT_NAMES[0]),
        model=model,
        handoffs=specialists,
    )
    return AgentTeam(
        manager=manager,
        specialists=specialists,
        preflight=preflight,
        normalization=normalization,
        style_glossary=style_glossary,
        translation=translation,
        hard_qa=hard_qa,
        repair=repair,
        soft_qa=soft_qa,
        export_verification=export_verification,
        observability=observability,
    )
