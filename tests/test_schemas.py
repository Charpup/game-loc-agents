import pytest
from pydantic import ValidationError

from game_loc_agents.schemas import SourceRow, RunManifest


def test_source_row_rejects_empty_row_id():
    with pytest.raises(ValidationError):
        SourceRow(row_id="", source="Start Game")


def test_manifest_rejects_unsupported_zh_variant(tmp_path):
    with pytest.raises(ValidationError):
        RunManifest.create(run_dir=tmp_path, source_locale="en-US", target_locale="zh-TW")


def test_manifest_records_deterministic_artifact_paths(tmp_path):
    manifest = RunManifest.create(run_dir=tmp_path, source_locale="en-US", target_locale="zh-CN")

    assert manifest.source_locale == "en-US"
    assert manifest.target_locale == "zh-CN"
    assert manifest.artifacts.normalized_csv == tmp_path / "normalized.csv"
    assert manifest.artifacts.final_report == tmp_path / "final_report.json"
