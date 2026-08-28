from __future__ import annotations

from polymarket_judge.schemas import BacktestTrade, EnsembleVerdict, SignalAction


class PaperExecutionEngine:
    """Records paper trades without touching live Polymarket credentials."""

    def __init__(self) -> None:
        self.trades: list[BacktestTrade] = []

    def submit(self, verdict: EnsembleVerdict, *, price: float) -> BacktestTrade | None:
        signal = verdict.signal
        if verdict.final_action not in {SignalAction.BUY, SignalAction.SELL}:
            return None

        trade = BacktestTrade(
            market_id=signal.market_id,
            action=verdict.final_action,
            side=signal.side,
            entry_price=price,
            exit_price=price,
            notional_usd=signal.notional_usd,
            confidence=verdict.confidence,
            pnl_usd=0.0,
        )
        self.trades.append(trade)
        return trade
