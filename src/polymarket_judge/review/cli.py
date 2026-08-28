from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import BaseModel

from polymarket_judge.review.packets import build_cursor_grok_review_packet
from polymarket_judge.schemas import (
    BacktestReport,
    EnsembleVerdict,
    MarketFeatures,
    StrategySignal,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a Markdown review packet for the local Grok app."
    )
    parser.add_argument("--features", required=True, help="Path to MarketFeatures JSON.")
    parser.add_argument("--signal", required=True, help="Path to StrategySignal JSON.")
    parser.add_argument("--verdict", help="Optional path to EnsembleVerdict JSON.")
    parser.add_argument("--backtest", help="Optional path to BacktestReport JSON.")
    parser.add_argument(
        "--title",
        default="Polymarket Strategy Grok Review",
        help="Markdown title for the review packet.",
    )
    parser.add_argument(
        "--output",
        help="Optional output Markdown path. If omitted, writes to stdout.",
    )

    args = parser.parse_args(argv)
    packet = build_cursor_grok_review_packet(
        title=args.title,
        features=_load_model(Path(args.features), MarketFeatures),
        signal=_load_model(Path(args.signal), StrategySignal),
        verdict=_load_optional_model(args.verdict, EnsembleVerdict),
        backtest_report=_load_optional_model(args.backtest, BacktestReport),
    )

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(packet + "\n", encoding="utf-8")
    else:
        sys.stdout.write(packet + "\n")

    return 0


def _load_optional_model[T: BaseModel](
    path: str | None,
    model_type: type[T],
) -> T | None:
    if not path:
        return None
    return _load_model(Path(path), model_type)


def _load_model[T: BaseModel](path: Path, model_type: type[T]) -> T:
    return model_type.model_validate_json(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    raise SystemExit(main())
