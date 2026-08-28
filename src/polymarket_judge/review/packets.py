from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel

from polymarket_judge.schemas import (
    BacktestReport,
    EnsembleVerdict,
    MarketFeatures,
    StrategySignal,
)


def build_cursor_grok_review_packet(
    *,
    signal: StrategySignal,
    features: MarketFeatures,
    verdict: EnsembleVerdict | None = None,
    backtest_report: BacktestReport | None = None,
    title: str = "Polymarket Strategy Grok Review",
) -> str:
    """Build a Markdown packet to paste into a local Grok app or Cursor Grok chat."""

    sections = [
        f"# {title}",
        "",
        "You are reviewing a Polymarket quantitative strategy decision.",
        "Focus on data leakage, weak assumptions, market ambiguity, and whether to HOLD.",
        "",
        "Return one of: APPROVE_FOR_RESEARCH, REQUEST_CHANGES, REJECT_FOR_TRADING.",
        "Include risk flags and concrete changes before any paper-trading promotion.",
        "",
        "## Review questions",
        "- Does the strategy use future information or unresolved market leakage?",
        "- Is the expected edge large enough after spread, liquidity, and uncertainty?",
        "- Should this case escalate to a stronger judge or be forced to HOLD?",
        "- What evidence is missing before paper trading?",
        "",
        "## Market features",
        _json_block(features),
        "",
        "## Strategy signal",
        _json_block(signal),
    ]

    if verdict is not None:
        sections.extend(["", "## Current ensemble verdict", _json_block(verdict)])

    if backtest_report is not None:
        sections.extend(["", "## Backtest report", _json_block(backtest_report)])

    sections.extend(
        [
            "",
            "## Reviewer output format",
            "```text",
            "decision: APPROVE_FOR_RESEARCH | REQUEST_CHANGES | REJECT_FOR_TRADING",
            "risk_flags:",
            "- ...",
            "required_changes:",
            "- ...",
            "notes: ...",
            "```",
            "",
            f"Generated at: {datetime.now(UTC).isoformat()}",
        ]
    )
    return "\n".join(sections)


def _json_block(model: BaseModel) -> str:
    return "```json\n" + model.model_dump_json(indent=2) + "\n```"
