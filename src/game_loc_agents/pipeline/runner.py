from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from agents import Runner

from game_loc_agents.agents.team import build_agent_team
from game_loc_agents.quality.hard_qa import run_hard_qa
from game_loc_agents.quality.prompt_gate import run_prompt_gate
from game_loc_agents.quality.publication_audit import audit_publication
from game_loc_agents.quality.soft_qa import run_soft_qa
from game_loc_agents.schemas import (
    NormalizedRow,
    RunArtifacts,
    RunManifest,
    SmokeResult,
    TranslationBatch,
    TranslationRow,
)
from game_loc_agents.tools.csv_io import (
    load_source_csv,
    write_final_csv,
    write_normalized_csv,
    write_translations_csv,
)
from game_loc_agents.tools.placeholders import freeze_row, rehydrate_text


MOCK_TRANSLATIONS = {
    "Start Game": "开始游戏",
    "Collect __GLA_TOKEN_0000__ coins": "收集 __GLA_TOKEN_0000__ 枚金币",
    "__GLA_TOKEN_0000__Warning__GLA_TOKEN_0001__: Low health": "__GLA_TOKEN_0000__警告__GLA_TOKEN_0001__：生命值低",
}


class PipelineBlocked(RuntimeError):
    pass


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(data, "model_dump"):
        payload = data.model_dump(mode="json")
    else:
        payload = data
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _record_manifest(manifest: RunManifest, stage: str) -> None:
    manifest.stages.append(stage)
    _write_json(manifest.artifacts.manifest, manifest)


def _mock_translate(rows: list[NormalizedRow]) -> list[TranslationRow]:
    translated: list[TranslationRow] = []
    for row in rows:
        if row.status == "skipped_empty":
            translated.append(
                TranslationRow(
                    row_id=row.row_id,
                    normalized_source=row.normalized_source,
                    translation="",
                    signature=row.signature,
                    status="skipped_empty",
                )
            )
            continue
        translation = MOCK_TRANSLATIONS.get(row.normalized_source, f"[ZH] {row.normalized_source}")
        translated.append(
            TranslationRow(
                row_id=row.row_id,
                normalized_source=row.normalized_source,
                translation=translation,
                signature=row.signature,
            )
        )
    return translated


def agents_sdk_live_translate(rows: list[NormalizedRow], model: str) -> list[TranslationRow]:
    if not os.environ.get("OPENAI_API_KEY"):
        raise PipelineBlocked("OPENAI_API_KEY is required for live smoke mode")
    team = build_agent_team(model=model)
    payload = {
        "task": "Translate normalized game UI strings from English to zh-CN.",
        "constraints": [
            "Preserve row_id, row order, and row count.",
            "Preserve every __GLA_TOKEN_0000__ style token exactly.",
            "Return only structured TranslationBatch rows.",
            "Empty skipped rows must remain empty with skipped_empty status.",
        ],
        "rows": [row.model_dump(mode="json") for row in rows],
    }
    result = Runner.run_sync(team.translation, json.dumps(payload, ensure_ascii=False))
    if isinstance(result.final_output, TranslationBatch):
        return result.final_output.rows
    return TranslationBatch.model_validate(result.final_output).rows


def _rehydrate(translated: list[TranslationRow], normalized: list[NormalizedRow]) -> list[TranslationRow]:
    by_id = {row.row_id: row for row in normalized}
    final_rows: list[TranslationRow] = []
    for row in translated:
        source = by_id[row.row_id]
        final_rows.append(
            TranslationRow(
                row_id=row.row_id,
                normalized_source=row.normalized_source,
                translation=rehydrate_text(row.translation, source.tokens),
                signature=row.signature,
                status=row.status,
            )
        )
    return final_rows


def _smoke_result(
    normalized: list[NormalizedRow],
    translated: list[TranslationRow],
    hard_status: str,
    soft_status: str,
    prompt_gate_status: str,
    publication_audit_status: str,
) -> SmokeResult:
    row_count_match = len(normalized) == len(translated)
    signatures_match = [row.signature for row in normalized] == [row.signature for row in translated]
    status = (
        "PASS"
        if row_count_match
        and signatures_match
        and hard_status == "PASS"
        and soft_status == "PASS"
        and prompt_gate_status == "PASS"
        and publication_audit_status == "PASS"
        else "FAIL"
    )
    return SmokeResult(
        status=status,
        row_count_match=row_count_match,
        placeholder_signatures_match=signatures_match,
        hard_qa_status=hard_status,  # type: ignore[arg-type]
        soft_qa_status=soft_status,  # type: ignore[arg-type]
        prompt_gate_status=prompt_gate_status,  # type: ignore[arg-type]
        publication_audit_status=publication_audit_status,  # type: ignore[arg-type]
    )


def run_pipeline(
    input_csv: Path,
    output_dir: Path,
    target_locale: str = "zh-CN",
    source_locale: str = "en-US",
    mode: Literal["mock", "live"] = "mock",
    model: str = "gpt-5-mini",
) -> RunManifest:
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = RunManifest.create(output_dir, source_locale=source_locale, target_locale=target_locale, mode=mode)
    _record_manifest(manifest, "preflight")
    build_agent_team(model=model)

    try:
        source_rows = load_source_csv(input_csv)
    except ValueError as exc:
        manifest.status = "FAIL"
        _write_json(manifest.artifacts.final_report, {"status": "FAIL", "blocker": str(exc)})
        raise PipelineBlocked(str(exc)) from exc

    prompt_gate = run_prompt_gate()
    _write_json(manifest.artifacts.prompt_gate, prompt_gate)
    if prompt_gate.status != "PASS":
        manifest.status = "FAIL"
        _write_json(manifest.artifacts.final_report, {"status": "FAIL", "blocker": "prompt gate failed"})
        raise PipelineBlocked("prompt gate failed")

    publication_audit = audit_publication(Path.cwd())
    _write_json(manifest.artifacts.publication_audit, publication_audit)
    if publication_audit.status != "PASS":
        manifest.status = "FAIL"
        _write_json(manifest.artifacts.final_report, {"status": "FAIL", "blocker": "publication audit failed"})
        raise PipelineBlocked("publication audit failed")

    normalized = [freeze_row(row.row_id, row.source) for row in source_rows]
    write_normalized_csv(manifest.artifacts.normalized_csv, normalized)
    _write_json(manifest.artifacts.placeholder_map, [row.model_dump(mode="json") for row in normalized])
    _record_manifest(manifest, "normalize")

    _write_json(
        manifest.artifacts.style_glossary,
        {
            "source_locale": source_locale,
            "target_locale": target_locale,
            "style": "concise Simplified Chinese game UI",
            "forbidden_terms": ["TODO", "FIXME"],
        },
    )
    _record_manifest(manifest, "style_glossary")

    translated = _mock_translate(normalized) if mode == "mock" else agents_sdk_live_translate(normalized, model)
    write_translations_csv(manifest.artifacts.translations_csv, translated)
    _record_manifest(manifest, "translate")

    hard_report = run_hard_qa(normalized, translated)
    _write_json(manifest.artifacts.hard_qa_report, hard_report)
    if hard_report.status != "PASS":
        _write_json(manifest.artifacts.review_queue, {"repair_tasks": [issue.model_dump(mode="json") for issue in hard_report.issues]})
        manifest.status = "REVIEW"
        _write_json(manifest.artifacts.manifest, manifest)
        raise PipelineBlocked("hard QA failed; review queue written")
    _record_manifest(manifest, "hard_qa")

    soft_report = run_soft_qa(translated)
    _write_json(manifest.artifacts.soft_qa_report, soft_report)
    _write_json(manifest.artifacts.review_queue, {"repair_tasks": []})
    _record_manifest(manifest, "soft_qa")

    final_rows = _rehydrate(translated, normalized)
    write_final_csv(manifest.artifacts.final_csv, final_rows)
    _record_manifest(manifest, "export")

    smoke = _smoke_result(
        normalized,
        translated,
        hard_report.status,
        soft_report.status,
        prompt_gate.status,
        publication_audit.status,
    )
    _write_json(manifest.artifacts.smoke_result, smoke)
    _write_json(manifest.artifacts.trace_summary, {"agents": 10, "handoffs_configured": 9, "mode": mode})
    manifest.status = smoke.status
    _write_json(
        manifest.artifacts.final_report,
        {
            "status": manifest.status,
            "mode": mode,
            "artifacts": RunArtifacts.for_run_dir(output_dir).model_dump(mode="json"),
            "prompt_gate_status": prompt_gate.status,
            "publication_audit_status": publication_audit.status,
            "smoke_status": smoke.status,
            "hard_qa_status": hard_report.status,
            "soft_qa_status": soft_report.status,
        },
    )
    _record_manifest(manifest, "observability")
    return manifest
