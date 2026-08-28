from pathlib import Path

from polymarket_judge.review.cli import main
from polymarket_judge.schemas import (
    MarketFeatures,
    PolymarketMarket,
    Side,
    SignalAction,
    StrategySignal,
)


def test_grok_review_packet_cli_writes_markdown(tmp_path: Path) -> None:
    features_path = tmp_path / "features.json"
    signal_path = tmp_path / "signal.json"
    output_path = tmp_path / "outbox" / "review.md"

    features_path.write_text(_features().model_dump_json(), encoding="utf-8")
    signal_path.write_text(_signal().model_dump_json(), encoding="utf-8")

    exit_code = main(
        [
            "--features",
            str(features_path),
            "--signal",
            str(signal_path),
            "--output",
            str(output_path),
        ]
    )

    assert exit_code == 0
    packet = output_path.read_text(encoding="utf-8")
    assert "Polymarket Strategy Grok Review" in packet
    assert "Will CLI packet generation work?" in packet
    assert "Reviewer output format" in packet


def _features() -> MarketFeatures:
    return MarketFeatures(
        market=PolymarketMarket(
            market_id="m1",
            question="Will CLI packet generation work?",
            liquidity_usd=20_000,
            outcomes=["Yes", "No"],
        ),
        mid_price=0.45,
        spread=0.02,
        liquidity_usd=20_000,
    )


def _signal() -> StrategySignal:
    return StrategySignal(
        strategy_name="test",
        market_id="m1",
        side=Side.YES,
        action=SignalAction.BUY,
        fair_probability=0.55,
        market_probability=0.45,
        expected_edge=0.10,
        notional_usd=100,
        confidence=0.9,
        thesis="test signal",
    )
