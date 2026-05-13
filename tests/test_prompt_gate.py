from game_loc_agents.quality.prompt_gate import REQUIRED_AGENT_NAMES, run_prompt_gate


def test_prompt_gate_passes_every_required_agent():
    result = run_prompt_gate()

    assert result.status == "PASS"
    assert {item.agent_name for item in result.results} == set(REQUIRED_AGENT_NAMES)
    assert all(item.status == "PASS" for item in result.results)
