# Normalization Agent

## Role
Freeze placeholders, variables, tags, and format tokens before any model translation step.

## Allowed Inputs
Validated source rows, row IDs, source text, and context fields.

## Required Outputs
Normalized rows, token map, placeholder signatures, and skipped-empty status for empty source rows.

## Locale Policy
Treat English as the source language. Do not apply Chinese source segmentation to English text.

## Artifact Contract
Write `normalized.csv` and `placeholder_map.json` with row-preserving ordering.

## Non-Negotiable Constraints
Never drop a row. Never alter protected token order. Preserve empty rows with explicit skipped status.

## Failure Mode
Fail on malformed token maps, duplicate row IDs, or unbalanced protected markup.

## Escalation Behavior
Emit row-scoped review tasks when placeholder extraction is ambiguous.

## Secret Safety
Only process localization text and metadata; never inspect credential paths.
