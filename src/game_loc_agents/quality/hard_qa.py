from __future__ import annotations

import re

from game_loc_agents.schemas import NormalizedRow, QAIssue, QAReport, TranslationRow

TOKEN_PATTERN = re.compile(r"__GLA_TOKEN_\d{4}__")
FORBIDDEN_PATTERNS = ["TODO", "FIXME", "sk-", "OPENAI_API_KEY"]


def _tokens(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text)


def run_hard_qa(normalized: list[NormalizedRow], translated: list[TranslationRow]) -> QAReport:
    issues: list[QAIssue] = []
    if len(normalized) != len(translated):
        issues.append(
            QAIssue(
                code="ROW_COUNT_MISMATCH",
                severity="blocker",
                message=f"expected {len(normalized)} rows, got {len(translated)}",
            )
        )

    translated_by_id = {row.row_id: row for row in translated}
    normalized_ids = [row.row_id for row in normalized]
    translated_ids = [row.row_id for row in translated]
    if normalized_ids != translated_ids:
        issues.append(
            QAIssue(
                code="ROW_ID_MISMATCH",
                severity="blocker",
                message="translated row order or identity does not match source rows",
            )
        )

    for src in normalized:
        out = translated_by_id.get(src.row_id)
        if out is None:
            continue
        expected_tokens = _tokens(src.normalized_source)
        actual_tokens = _tokens(out.translation)
        if expected_tokens != actual_tokens:
            issues.append(
                QAIssue(
                    row_id=src.row_id,
                    code="PLACEHOLDER_TOKEN_MISMATCH",
                    severity="blocker",
                    message=f"expected tokens {expected_tokens}, got {actual_tokens}",
                )
            )
        if src.status != "skipped_empty" and not out.translation.strip():
            issues.append(
                QAIssue(
                    row_id=src.row_id,
                    code="EMPTY_TRANSLATION",
                    severity="blocker",
                    message="non-empty source has empty translation",
                )
            )
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in out.translation:
                issues.append(
                    QAIssue(
                        row_id=src.row_id,
                        code="FORBIDDEN_PATTERN",
                        severity="blocker",
                        message=f"translation contains forbidden pattern {pattern}",
                    )
                )

    return QAReport(status="FAIL" if issues else "PASS", issues=issues)
