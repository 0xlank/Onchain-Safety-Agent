"""CLI entry point — `python -m src.cli 0xADDRESS`."""
from __future__ import annotations

import argparse
import json
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.orchestrator import analyze


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(
        prog="onchain-safety",
        description="On-chain safety and explainability agent for crypto users.",
    )
    parser.add_argument("target", help="Ethereum address (wallet or token) or tx hash")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of pretty report")
    args = parser.parse_args()

    console = Console()
    console.print(Panel.fit(f"[bold cyan]Analyzing[/]: {args.target}", border_style="cyan"))

    try:
        result = analyze(args.target)
    except Exception as e:
        console.print(f"[bold red]Error:[/] {e}")
        return 1

    if args.json:
        print(json.dumps(result, indent=2, default=str))
        return 0

    plan = result.get("plan", {})
    console.print(f"[dim]Plan:[/] {plan.get('input_type')} — {plan.get('reason')}")
    console.print(f"[dim]Pipeline:[/] {' → '.join(plan.get('pipeline', []))}\n")

    if "report" in result:
        console.print(Markdown(result["report"]))

    if "risk" in result and result["risk"]:
        risk = result["risk"]
        verdict = risk.get("verdict", "unknown")
        score = risk.get("risk_score", "?")
        color = {
            "low_risk": "green",
            "medium_risk": "yellow",
            "high_risk": "red",
            "honeypot": "red",
        }.get(verdict, "white")
        console.print(
            Panel.fit(
                f"[bold {color}]{verdict.upper()}[/] — risk score [bold]{score}[/]",
                border_style=color,
            )
        )

    console.print("\n[dim]This is signal analysis, not financial advice.[/]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
