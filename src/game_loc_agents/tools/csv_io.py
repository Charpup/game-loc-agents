from __future__ import annotations

import csv
from pathlib import Path

from game_loc_agents.schemas import NormalizedRow, SourceRow, TranslationRow


def load_source_csv(path: Path) -> list[SourceRow]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = {"row_id", "source"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("input CSV must include row_id and source columns")
        rows = [
            SourceRow(
                row_id=row.get("row_id", ""),
                source=row.get("source", ""),
                context=row.get("context", ""),
            )
            for row in reader
        ]
    seen: set[str] = set()
    duplicates: set[str] = set()
    for row in rows:
        if row.row_id in seen:
            duplicates.add(row.row_id)
        seen.add(row.row_id)
    if duplicates:
        raise ValueError(f"duplicate row_id values: {', '.join(sorted(duplicates))}")
    return rows


def write_normalized_csv(path: Path, rows: list[NormalizedRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "source", "normalized_source", "status"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row.model_dump(include={"row_id", "source", "normalized_source", "status"}))


def write_translations_csv(path: Path, rows: list[TranslationRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "normalized_source", "translation", "status"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row.model_dump(include={"row_id", "normalized_source", "translation", "status"}))


def write_final_csv(path: Path, rows: list[TranslationRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row_id", "translation", "status"])
        writer.writeheader()
        for row in rows:
            writer.writerow({"row_id": row.row_id, "translation": row.translation, "status": row.status})
