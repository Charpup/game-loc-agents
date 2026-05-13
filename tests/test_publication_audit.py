from game_loc_agents.quality.publication_audit import audit_publication


def test_publication_audit_detects_secret_like_content(tmp_path):
    (tmp_path / "ok.py").write_text("print('hello')\n", encoding="utf-8")
    fake_key = "sk-" + "test-secret"
    key_name = "OPENAI" + "_API_KEY"
    (tmp_path / "bad.txt").write_text(f"{key_name}={fake_key}\n", encoding="utf-8")

    result = audit_publication(tmp_path)

    assert result.status == "FAIL"
    assert any(finding.code == "SECRET_PATTERN" for finding in result.findings)
