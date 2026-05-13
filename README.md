# game-loc-agents

Clean OpenAI Agents SDK rewrite of a game localization pipeline. This release
supports English to Simplified Chinese (`en-US` -> `zh-CN`).

The pipeline preserves production safety contracts:

- input row count equals output row count
- placeholders and tags are frozen before translation and restored after export
- hard QA blocks delivery
- repair is scoped to flagged rows
- each run writes machine-readable artifacts and smoke PASS/FAIL evidence

## Quick Start

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m game_loc_agents.cli smoke --input examples\smoke_en_zh.csv --target zh-CN --mock
```

Live translation requires `OPENAI_API_KEY` in the environment:

```powershell
.\.venv\Scripts\python.exe -m game_loc_agents.cli smoke --input examples\smoke_en_zh.csv --target zh-CN --live
```
