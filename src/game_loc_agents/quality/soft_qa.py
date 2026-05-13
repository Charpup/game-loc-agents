from __future__ import annotations

from game_loc_agents.schemas import QAIssue, QAReport, TranslationRow


def run_soft_qa(rows: list[TranslationRow]) -> QAReport:
    issues: list[QAIssue] = []
    for row in rows:
        if row.status != "skipped_empty" and len(row.translation) > 120:
            issues.append(
                QAIssue(
                    row_id=row.row_id,
                    code="UI_LENGTH_RISK",
                    severity="major",
                    message="translation may be too long for compact UI",
                )
            )
    return QAReport(status="FAIL" if any(i.severity == "major" for i in issues) else "PASS", issues=issues)
