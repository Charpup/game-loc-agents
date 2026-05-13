from __future__ import annotations

import re

from game_loc_agents.schemas import FrozenToken, NormalizedRow

TOKEN_RE = re.compile(r"(<\/?[A-Za-z][^>]*>|%[sdif]|{\w+}|{{[^{}]+}}|\[[A-Z_]+])")


def freeze_row(row_id: str, text: str) -> NormalizedRow:
    tokens: list[FrozenToken] = []

    def replace(match: re.Match[str]) -> str:
        value = match.group(0)
        token = f"__GLA_TOKEN_{len(tokens):04d}__"
        kind = "tag" if value.startswith("<") else "placeholder"
        tokens.append(FrozenToken(token=token, value=value, kind=kind))
        return token

    normalized = TOKEN_RE.sub(replace, text)
    status = "skipped_empty" if text == "" else "ready"
    return NormalizedRow(
        row_id=row_id,
        source=text,
        normalized_source=normalized,
        signature=[item.value for item in tokens],
        tokens=tokens,
        status=status,
    )


def rehydrate_text(text: str, tokens: list[FrozenToken]) -> str:
    restored = text
    for frozen in tokens:
        restored = restored.replace(frozen.token, frozen.value)
    unknown = re.findall(r"__GLA_TOKEN_\d{4}__", restored)
    if unknown:
        raise ValueError(f"unknown frozen token(s): {', '.join(sorted(set(unknown)))}")
    return restored
