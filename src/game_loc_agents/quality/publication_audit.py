from __future__ import annotations

import re
from pathlib import Path

from game_loc_agents.schemas import AuditFinding, AuditReport

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"(?i)(openai_api_key|api[_-]?key|secret)[ \t]*=[ \t]*['\"]?[^'\"\s]{6,}"),
]
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "dist", "build", "runs"}
SKIP_SUFFIXES = {".pyc", ".pyd", ".dll", ".exe", ".png", ".jpg", ".jpeg", ".zip", ".whl"}


def audit_publication(root: Path) -> AuditReport:
    findings: list[AuditFinding] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                if path.name == ".env.example" and match.group(0).endswith("="):
                    continue
                findings.append(
                    AuditFinding(
                        path=path,
                        code="SECRET_PATTERN",
                        message=f"secret-like pattern in {path.name}",
                    )
                )
    return AuditReport(status="FAIL" if findings else "PASS", findings=findings)
