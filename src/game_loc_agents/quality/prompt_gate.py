from __future__ import annotations

from pathlib import Path

from game_loc_agents.schemas import PromptGateItem, PromptGateReport

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = PACKAGE_ROOT / "prompts"

REQUIRED_AGENT_NAMES = [
    "Pipeline Manager Agent",
    "Preflight Agent",
    "Normalization Agent",
    "Style + Glossary Agent",
    "Translation Agent",
    "Hard QA Agent",
    "Repair Agent",
    "Soft QA Agent",
    "Export + Verification Agent",
    "Observability Agent",
]

REQUIRED_SECTIONS = [
    "Role",
    "Allowed Inputs",
    "Required Outputs",
    "Locale Policy",
    "Artifact Contract",
    "Non-Negotiable Constraints",
    "Failure Mode",
    "Escalation Behavior",
    "Secret Safety",
]


def prompt_path_for(agent_name: str) -> Path:
    slug = (
        agent_name.lower()
        .replace("+", "plus")
        .replace(" ", "_")
        .replace("__", "_")
    )
    return PROMPT_DIR / f"{slug}.md"


def run_prompt_gate() -> PromptGateReport:
    items: list[PromptGateItem] = []
    for agent_name in REQUIRED_AGENT_NAMES:
        path = prompt_path_for(agent_name)
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        missing = [section for section in REQUIRED_SECTIONS if f"## {section}" not in text]
        api_key_assignment = "OPENAI" + "_API_KEY="
        if "sk-" in text or api_key_assignment in text:
            missing.append("no hardcoded secrets")
        items.append(
            PromptGateItem(
                agent_name=agent_name,
                prompt_path=path,
                status="FAIL" if missing else "PASS",
                missing_sections=missing,
            )
        )
    return PromptGateReport(
        status="FAIL" if any(item.status == "FAIL" for item in items) else "PASS",
        results=items,
    )
