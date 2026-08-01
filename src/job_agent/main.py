"""CLI entrypoint for the single multi-skill job agent."""

from __future__ import annotations

import argparse
import sys

from job_agent.agent.orchestrator import output_to_json, output_to_text, run_agent
from job_agent.models.contracts import OrchestratorInput


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="job-agent",
        description="Find latest Singapore jobs and rank them against a resume.",
    )
    parser.add_argument("--resume", required=True, help="Path to resume file (.txt or .md)")
    parser.add_argument("--target-location", default="Singapore", help="Target location filter")
    parser.add_argument("--max-results", type=int, default=40, help="Maximum jobs to evaluate")
    parser.add_argument("--top-n", type=int, default=10, help="Number of recommendations to return")
    parser.add_argument(
        "--exclude-remote",
        action="store_true",
        help="Exclude remote jobs from search results",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--output-json-path", help="Optional file path to persist full JSON output")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        result = run_agent(
            OrchestratorInput(
                resume_path=args.resume,
                target_location=args.target_location,
                max_results=args.max_results,
                top_n=args.top_n,
                include_remote=not args.exclude_remote,
                output_json_path=args.output_json_path,
            )
        )
    except Exception as exc:  # noqa: BLE001 - CLI should show actionable errors
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(output_to_json(result))
    else:
        print(output_to_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
