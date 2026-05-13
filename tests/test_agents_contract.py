from game_loc_agents.agents.team import build_agent_team
from game_loc_agents.pipeline.runner import agents_sdk_live_translate
from game_loc_agents.schemas import NormalizedRow, TranslationBatch, TranslationRow


def test_agent_team_defines_manager_handoffs_and_specialists():
    team = build_agent_team(model="gpt-5-mini")

    assert team.manager.name == "Pipeline Manager Agent"
    assert {agent.name for agent in team.specialists} == {
        "Preflight Agent",
        "Normalization Agent",
        "Style + Glossary Agent",
        "Translation Agent",
        "Hard QA Agent",
        "Repair Agent",
        "Soft QA Agent",
        "Export + Verification Agent",
        "Observability Agent",
    }
    assert len(team.manager.handoffs) == len(team.specialists)
    assert team.translation.output_type is not None


def test_live_translation_uses_agents_sdk_runner(monkeypatch):
    calls = {}

    class FakeResult:
        final_output = TranslationBatch(
            rows=[
                TranslationRow(
                    row_id="r1",
                    normalized_source="Start Game",
                    translation="开始游戏",
                    signature=[],
                )
            ]
        )

    def fake_run_sync(agent, prompt):
        calls["agent"] = agent
        calls["prompt"] = prompt
        return FakeResult()

    monkeypatch.setenv("OPENAI_API_KEY", "present-but-not-used")
    monkeypatch.setattr("game_loc_agents.pipeline.runner.Runner.run_sync", fake_run_sync)

    rows = [NormalizedRow(row_id="r1", source="Start Game", normalized_source="Start Game", signature=[])]
    result = agents_sdk_live_translate(rows, model="gpt-5-mini")

    assert result[0].translation == "开始游戏"
    assert calls["agent"].name == "Translation Agent"
    assert "row_id" in calls["prompt"]
