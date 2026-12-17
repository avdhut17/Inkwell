"""CLI runner for InkWell model evaluation.

Usage:
    python -m tests.eval.runner
    python -m tests.eval.runner --model gemma3:4b
    python -m tests.eval.runner --output report.json
"""
import asyncio
import json
import sys
import argparse
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.ai import OllamaClient
from tests.eval import run_evaluation, print_report, EVAL_CASES


async def main():
    parser = argparse.ArgumentParser(description="Run InkWell model evaluation")
    parser.add_argument("--model", default=None, help="Model to evaluate (default: from settings)")
    parser.add_argument("--output", default=None, help="Output JSON file path")
    parser.add_argument("--quiet", action="store_true", help="Only print summary, not full report")
    args = parser.parse_args()

    print("Initializing Ollama client...")
    client = OllamaClient()

    # Check Ollama health
    healthy = await client.health_check()
    if not healthy:
        print("WARNING: Ollama is not available or model not found.")
        print("Make sure Ollama is running and the model is pulled.")
        print(f"Run: ollama pull {args.model or 'gemma3:4b'}")
        return 1

    print(f"Running evaluation against model: {args.model or 'default'}")
    print(f"Cases: {len(EVAL_CASES)}")
    print()

    report = await run_evaluation(client, model=args.model)

    if not args.quiet:
        print_report(report)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"Report saved to: {args.output}")

    return 0 if report["pass_rate"] >= 0.8 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)