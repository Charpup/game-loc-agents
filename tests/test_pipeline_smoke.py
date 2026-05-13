import csv
import json

import pytest

from game_loc_agents.pipeline.runner import PipelineBlocked, run_pipeline
from game_loc_agents.schemas import PromptGateItem, PromptGateReport


def test_mock_smoke_en_to_zh_preserves_rows_and_placeholders(tmp_path):
    input_csv = tmp_path / "input.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "source", "context"])
        writer.writeheader()
        writer.writerow({"row_id": "menu.start", "source": "Start Game", "context": "button"})
        writer.writerow({"row_id": "hud.coins", "source": "Collect {count} coins", "context": "hud"})
        writer.writerow({"row_id": "empty", "source": "", "context": "empty"})

    result = run_pipeline(input_csv=input_csv, output_dir=tmp_path / "run", target_locale="zh-CN", mode="mock")

    assert result.status == "PASS"
    final_rows = list(csv.DictReader(result.artifacts.final_csv.open(encoding="utf-8")))
    assert len(final_rows) == 3
    assert final_rows[1]["translation"] == "收集 {count} 枚金币"
    smoke = json.loads(result.artifacts.smoke_result.read_text(encoding="utf-8"))
    assert smoke["status"] == "PASS"
    assert smoke["row_count_match"] is True
    assert smoke["placeholder_signatures_match"] is True


def test_pipeline_rejects_duplicate_row_ids(tmp_path):
    input_csv = tmp_path / "input.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "source"])
        writer.writeheader()
        writer.writerow({"row_id": "dup", "source": "Start Game"})
        writer.writerow({"row_id": "dup", "source": "Collect {count} coins"})

    with pytest.raises(PipelineBlocked, match="duplicate row_id"):
        run_pipeline(input_csv=input_csv, output_dir=tmp_path / "run", mode="mock")


def test_prompt_gate_failure_blocks_delivery_before_export(tmp_path, monkeypatch):
    input_csv = tmp_path / "input.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "source"])
        writer.writeheader()
        writer.writerow({"row_id": "menu.start", "source": "Start Game"})

    def failing_prompt_gate():
        return PromptGateReport(
            status="FAIL",
            results=[
                PromptGateItem(
                    agent_name="Translation Agent",
                    prompt_path=tmp_path / "translation_agent.md",
                    status="FAIL",
                    missing_sections=["Secret Safety"],
                )
            ],
        )

    monkeypatch.setattr("game_loc_agents.pipeline.runner.run_prompt_gate", failing_prompt_gate)

    with pytest.raises(PipelineBlocked, match="prompt gate failed"):
        run_pipeline(input_csv=input_csv, output_dir=tmp_path / "run", mode="mock")
    assert not (tmp_path / "run" / "final.csv").exists()


def test_publication_audit_failure_blocks_delivery(tmp_path, monkeypatch):
    input_csv = tmp_path / "input.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "source"])
        writer.writeheader()
        writer.writerow({"row_id": "menu.start", "source": "Start Game"})

    def failing_audit(_root):
        from game_loc_agents.schemas import AuditFinding, AuditReport

        return AuditReport(
            status="FAIL",
            findings=[AuditFinding(path=tmp_path / "bad.txt", code="SECRET_PATTERN", message="blocked")],
        )

    monkeypatch.setattr("game_loc_agents.pipeline.runner.audit_publication", failing_audit)

    with pytest.raises(PipelineBlocked, match="publication audit failed"):
        run_pipeline(input_csv=input_csv, output_dir=tmp_path / "run", mode="mock")
