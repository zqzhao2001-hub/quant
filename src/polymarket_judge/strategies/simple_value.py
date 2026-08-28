from __future__ import annotations

from dataclasses import dataclass

from polymarket_judge.schemas import MarketFeatures, Side, SignalAction, StrategySignal
from polymarket_judge.strategies.base import Strategy


@dataclass(frozen=True)
class SimpleValueStrategy(Strategy):
    name: str = "simple_value"
    min_edge: float = 0.03
    notional_usd: float = 100.0

    def generate_signal(self, features: MarketFeatures) -> StrategySignal:
        market_probability = features.mid_price
        fair_probability = _estimate_fair_probability(features)

        if market_probability is None:
            return StrategySignal(
                strategy_name=self.name,
                market_id=features.market.market_id,
                side=Side.YES,
                action=SignalAction.SKIP,
                expected_edge=0,
                notional_usd=0,
                confidence=0,
                thesis="No order book mid price available.",
            )

        edge = fair_probability - market_probability
        action = SignalAction.BUY if edge >= self.min_edge else SignalAction.HOLD
        confidence = min(0.95, max(0.0, 0.50 + abs(edge)))

        return StrategySignal(
            strategy_name=self.name,
            market_id=features.market.market_id,
            side=Side.YES,
            action=action,
            fair_probability=fair_probability,
            market_probability=market_probability,
            expected_edge=edge,
            notional_usd=self.notional_usd if action == SignalAction.BUY else 0,
            confidence=confidence,
            thesis=(
                f"Estimated fair probability {fair_probability:.3f} versus "
                f"market probability {market_probability:.3f}."
            ),
        )


def _estimate_fair_probability(features: MarketFeatures) -> float:
    baseline = features.mid_price if features.mid_price is not None else 0.5
    liquidity_adjustment = 0.01 if features.liquidity_usd >= 10_000 else -0.01
    return min(0.99, max(0.01, baseline + liquidity_adjustment))
