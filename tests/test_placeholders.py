from game_loc_agents.tools.placeholders import freeze_row, rehydrate_text


def test_freeze_and_rehydrate_preserves_placeholders_and_tags():
    frozen = freeze_row("r1", "Collect {count} coins with <b>{player}</b>.")

    assert frozen.normalized_source == "Collect __GLA_TOKEN_0000__ coins with __GLA_TOKEN_0001____GLA_TOKEN_0002____GLA_TOKEN_0003__."
    assert frozen.signature == ["{count}", "<b>", "{player}", "</b>"]

    zh = "收集 __GLA_TOKEN_0000__ 枚金币，使用 __GLA_TOKEN_0001____GLA_TOKEN_0002____GLA_TOKEN_0003__。"
    assert rehydrate_text(zh, frozen.tokens) == "收集 {count} 枚金币，使用 <b>{player}</b>。"
