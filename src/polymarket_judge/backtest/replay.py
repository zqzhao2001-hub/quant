from __future__ import annotations

from dataclasses import dataclass

from polymarket_judge.judge.orchestrator import JudgeOrchestrator
from polymarket_judge.schemas import (
    BacktestReport,
    BacktestTrade,
    MarketFeatures,
    SignalAction,
)
from polymarket_judge.strategies.base import Strategy


@dataclass(frozen=True)
class HistoricalSample:
    features: MarketFeatures
    resolved_yes_price: float
    entry_price: float | None = None


class BacktestRunner:
    def __init__(
        self,
        *,
        strategy: Strategy,
        judge: JudgeOrchestrator,
        fee_bps: float = 0.0,
    ) -> None:
        self.strategy = strategy
        self.judge = judge
        self.fee_bps = fee_bps

    def run(self, samples: list[HistoricalSample]) -> BacktestReport:
        trades: list[BacktestTrade] = []
        skipped = 0

        for sample in samples:
            signal = self.strategy.generate_signal(sample.features)
            verdict = self.judge.evaluate(signal, sample.features)

            if not verdict.should_trade:
                skipped += 1
                continue

            entry_price = sample.entry_price
            if entry_price is None:
                entry_price = signal.market_probability or sample.features.mid_price
            if entry_price is None:
                skipped += 1
                continue

            exit_price = sample.resolved_yes_price
            if signal.action == SignalAction.SELL:
                pnl_usd = (entry_price - exit_price) * signal.notional_usd
            else:
                pnl_usd = (exit_price - entry_price) * signal.notional_usd

            fees_usd = signal.notional_usd * self.fee_bps / 10_000
            trades.append(
                BacktestTrade(
                    market_id=signal.market_id,
                    action=signal.action,
                    side=signal.side,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    notional_usd=signal.notional_usd,
                    confidence=verdict.confidence,
                    pnl_usd=pnl_usd,
                    fees_usd=fees_usd,
                )
            )

        return BacktestReport(
            strategy_name=self.strategy.name,
            trades=trades,
            skipped=skipped,
            metadata={"fee_bps": self.fee_bps, "sample_count": len(samples)},
        )
