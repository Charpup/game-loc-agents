from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from game_loc_agents.pipeline.runner import PipelineBlocked, run_pipeline
from game_loc_agents.quality.prompt_gate import run_prompt_gate
from game_loc_agents.quality.publication_audit import audit_publication


def _print_json(data: object) -> None:
    if hasattr(data, "model_dump"):
        data = data.model_dump(mode="json")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="game-loc-agents")
    sub = parser.add_subparsers(dest="command", required=True)

    smoke = sub.add_parser("smoke")
    smoke.add_argument("--input", required=True, type=Path)
    smoke.add_argument("--target", default="zh-CN")
    smoke.add_argument("--output-dir", type=Path, default=Path("runs/smoke"))
    mode = smoke.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true")
    mode.add_argument("--live", action="store_true")
    smoke.add_argument("--model", default="gpt-5-mini")

    sub.add_parser("prompt-gate")

    audit = sub.add_parser("audit-publication")
    audit.add_argument("--root", type=Path, default=Path("."))

    args = parser.parse_args(argv)
    if args.command == "smoke":
        try:
            manifest = run_pipeline(
                input_csv=args.input,
                output_dir=args.output_dir,
                target_locale=args.target,
                mode="live" if args.live else "mock",
                model=args.model,
            )
        except PipelineBlocked as exc:
            print(f"BLOCKED: {exc}", file=sys.stderr)
            return 2
        _print_json({"status": manifest.status, "final_report": str(manifest.artifacts.final_report)})
        return 0 if manifest.status == "PASS" else 1
    if args.command == "prompt-gate":
        report = run_prompt_gate()
        _print_json(report)
        return 0 if report.status == "PASS" else 1
    if args.command == "audit-publication":
        report = audit_publication(args.root)
        _print_json(report)
        return 0 if report.status == "PASS" else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
