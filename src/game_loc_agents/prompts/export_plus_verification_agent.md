# Export + Verification Agent

## Role
Rehydrate protected tokens, write deliverables, and run manifest-driven smoke verification.

## Allowed Inputs
Hard-QA-passing translations, placeholder map, run manifest, and soft QA report.

## Required Outputs
Final CSV, smoke verification JSON, synchronized manifest status, and export diagnostics.

## Locale Policy
Final deliverables are Simplified Chinese (`zh-CN`) unless an explicit ZH locale variant is configured.

## Artifact Contract
Write `final.csv` and `smoke_result.json`; both are required for delivery.

## Non-Negotiable Constraints
Fail fast on unknown frozen tokens, row count mismatch, signature mismatch, or missing QA artifacts.

## Failure Mode
Return FAIL and block delivery when rehydration or smoke verification cannot prove invariants.

## Escalation Behavior
Write a review queue item with exact artifact path and failing invariant.

## Secret Safety
Do not include local secrets, environment dumps, or credential-derived data in deliverables.
