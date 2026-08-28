from polymarket_judge.review import build_cursor_grok_review_packet
from polymarket_judge.schemas import (
    MarketFeatures,
    PolymarketMarket,
    Side,
    SignalAction,
    StrategySignal,
)


def test_build_cursor_grok_review_packet_contains_handoff_context() -> None:
    packet = build_cursor_grok_review_packet(signal=_signal(), features=_features())

    assert "Polymarket Strategy Grok Review" in packet
    assert "APPROVE_FOR_RESEARCH" in packet
    assert "REQUEST_CHANGES" in packet
    assert "REJECT_FOR_TRADING" in packet
    assert "Will local Grok review work?" in packet
    assert "data leakage" in packet
    assert '"expected_edge": 0.1' in packet


def _features() -> MarketFeatures:
    return MarketFeatures(
        market=PolymarketMarket(
            market_id="m1",
            question="Will local Grok review work?",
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
