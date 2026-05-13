from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Status = Literal["PASS", "FAIL", "REVIEW"]


class SourceRow(BaseModel):
    row_id: str = Field(min_length=1)
    source: str = ""
    context: str = ""


class FrozenToken(BaseModel):
    token: str
    value: str
    kind: Literal["placeholder", "tag"]


class NormalizedRow(BaseModel):
    row_id: str = Field(min_length=1)
    source: str = ""
    normalized_source: str = ""
    signature: list[str] = Field(default_factory=list)
    tokens: list[FrozenToken] = Field(default_factory=list)
    status: Literal["ready", "skipped_empty"] = "ready"


class TranslationRow(BaseModel):
    row_id: str = Field(min_length=1)
    normalized_source: str = ""
    translation: str = ""
    signature: list[str] = Field(default_factory=list)
    status: Literal["translated", "skipped_empty", "review"] = "translated"


class QAIssue(BaseModel):
    row_id: str | None = None
    code: str
    severity: Literal["blocker", "major", "minor"]
    message: str


class QAReport(BaseModel):
    status: Status
    issues: list[QAIssue] = Field(default_factory=list)


class RepairTask(BaseModel):
    row_id: str
    issue_codes: list[str]
    instruction: str


class PromptGateItem(BaseModel):
    agent_name: str
    prompt_path: Path
    status: Status
    missing_sections: list[str] = Field(default_factory=list)


class PromptGateReport(BaseModel):
    status: Status
    results: list[PromptGateItem]


class AuditFinding(BaseModel):
    path: Path
    code: str
    message: str


class AuditReport(BaseModel):
    status: Status
    findings: list[AuditFinding] = Field(default_factory=list)


class RunArtifacts(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    run_dir: Path
    manifest: Path
    normalized_csv: Path
    placeholder_map: Path
    style_glossary: Path
    translations_csv: Path
    hard_qa_report: Path
    soft_qa_report: Path
    review_queue: Path
    final_csv: Path
    smoke_result: Path
    prompt_gate: Path
    publication_audit: Path
    trace_summary: Path
    final_report: Path

    @classmethod
    def for_run_dir(cls, run_dir: Path) -> "RunArtifacts":
        return cls(
            run_dir=run_dir,
            manifest=run_dir / "manifest.json",
            normalized_csv=run_dir / "normalized.csv",
            placeholder_map=run_dir / "placeholder_map.json",
            style_glossary=run_dir / "style_glossary.json",
            translations_csv=run_dir / "translations.csv",
            hard_qa_report=run_dir / "hard_qa_report.json",
            soft_qa_report=run_dir / "soft_qa_report.json",
            review_queue=run_dir / "review_queue.json",
            final_csv=run_dir / "final.csv",
            smoke_result=run_dir / "smoke_result.json",
            prompt_gate=run_dir / "prompt_gate.json",
            publication_audit=run_dir / "publication_audit.json",
            trace_summary=run_dir / "trace_summary.json",
            final_report=run_dir / "final_report.json",
        )


class RunManifest(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    run_id: str
    created_at: str
    source_locale: str = "en-US"
    target_locale: str = "zh-CN"
    mode: Literal["mock", "live"] = "mock"
    artifacts: RunArtifacts
    stages: list[str] = Field(default_factory=list)
    status: Status | Literal["RUNNING"] = "RUNNING"

    @field_validator("target_locale")
    @classmethod
    def require_zh_target(cls, value: str) -> str:
        if value != "zh-CN":
            raise ValueError("this release supports zh-CN only")
        return value

    @classmethod
    def create(
        cls,
        run_dir: Path,
        source_locale: str = "en-US",
        target_locale: str = "zh-CN",
        mode: Literal["mock", "live"] = "mock",
    ) -> "RunManifest":
        created = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        return cls(
            run_id=run_dir.name,
            created_at=created,
            source_locale=source_locale,
            target_locale=target_locale,
            mode=mode,
            artifacts=RunArtifacts.for_run_dir(run_dir),
        )


class SmokeResult(BaseModel):
    status: Status
    row_count_match: bool
    placeholder_signatures_match: bool
    hard_qa_status: Status
    soft_qa_status: Status
    prompt_gate_status: Status
    publication_audit_status: Status


class TranslationBatch(BaseModel):
    rows: list[TranslationRow]
