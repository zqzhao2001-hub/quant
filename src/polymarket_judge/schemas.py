from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, computed_field, field_validator


class Side(StrEnum):
    YES = "YES"
    NO = "NO"


class SignalAction(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    SKIP = "SKIP"


class RiskFlag(StrEnum):
    LOW_LIQUIDITY = "LOW_LIQUIDITY"
    WIDE_SPREAD = "WIDE_SPREAD"
    HIGH_UNCERTAINTY = "HIGH_UNCERTAINTY"
    DATA_GAP = "DATA_GAP"
    PROMPT_DISAGREEMENT = "PROMPT_DISAGREEMENT"
    RESOLUTION_AMBIGUITY = "RESOLUTION_AMBIGUITY"
    BUDGET_LIMIT = "BUDGET_LIMIT"


class MarketStatus(StrEnum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    RESOLVED = "RESOLVED"
    UNKNOWN = "UNKNOWN"


class OrderBookLevel(BaseModel):
    price: float = Field(ge=0, le=1)
    size: float = Field(ge=0)


class OrderBookSnapshot(BaseModel):
    market_id: str
    token_id: str | None = None
    side: Side | None = None
    bids: list[OrderBookLevel] = Field(default_factory=list)
    asks: list[OrderBookLevel] = Field(default_factory=list)
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @computed_field
    @property
    def best_bid(self) -> float | None:
        return max((level.price for level in self.bids), default=None)

    @computed_field
    @property
    def best_ask(self) -> float | None:
        return min((level.price for level in self.asks), default=None)

    @computed_field
    @property
    def spread(self) -> float | None:
        if self.best_bid is None or self.best_ask is None:
            return None
        return max(0.0, self.best_ask - self.best_bid)


class PolymarketMarket(BaseModel):
    model_config = ConfigDict(extra="allow")

    market_id: str
    question: str
    slug: str | None = None
    url: HttpUrl | None = None
    status: MarketStatus = MarketStatus.UNKNOWN
    outcomes: list[str] = Field(default_factory=list)
    liquidity_usd: float = Field(default=0, ge=0)
    volume_usd: float = Field(default=0, ge=0)
    end_date: datetime | None = None
    resolved_outcome: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class MarketFeatures(BaseModel):
    market: PolymarketMarket
    mid_price: float | None = Field(default=None, ge=0, le=1)
    spread: float | None = Field(default=None, ge=0, le=1)
    liquidity_usd: float = Field(default=0, ge=0)
    days_to_resolution: float | None = None
    news_summary: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


class StrategySignal(BaseModel):
    strategy_name: str
    market_id: str
    side: Side
    action: SignalAction
    fair_probability: float | None = Field(default=None, ge=0, le=1)
    market_probability: float | None = Field(default=None, ge=0, le=1)
    expected_edge: float = Field(default=0)
    notional_usd: float = Field(default=0, ge=0)
    confidence: float = Field(default=0, ge=0, le=1)
    thesis: str = ""
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("action")
    @classmethod
    def skip_when_notional_zero(cls, action: SignalAction) -> SignalAction:
        return action


class JudgeVerdict(BaseModel):
    judge_name: str
    provider: str
    model: str
    action: SignalAction
    confidence: float = Field(ge=0, le=1)
    edge: float = Field(default=0)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    rationale: str
    raw_response: dict[str, Any] = Field(default_factory=dict)


class EnsembleVerdict(BaseModel):
    signal: StrategySignal
    verdicts: list[JudgeVerdict]
    final_action: SignalAction
    confidence: float = Field(ge=0, le=1)
    edge: float
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    rationale: str
    used_strong_judge: bool = False

    @computed_field
    @property
    def should_trade(self) -> bool:
        return self.final_action in {SignalAction.BUY, SignalAction.SELL}


class BacktestTrade(BaseModel):
    market_id: str
    action: SignalAction
    side: Side
    entry_price: float = Field(ge=0, le=1)
    exit_price: float = Field(ge=0, le=1)
    notional_usd: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    pnl_usd: float
    fees_usd: float = Field(default=0, ge=0)


class BacktestReport(BaseModel):
    strategy_name: str
    trades: list[BacktestTrade]
    skipped: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)

    @computed_field
    @property
    def total_pnl_usd(self) -> float:
        return sum(trade.pnl_usd - trade.fees_usd for trade in self.trades)

    @computed_field
    @property
    def trade_count(self) -> int:
        return len(self.trades)

    @computed_field
    @property
    def win_rate(self) -> float:
        if not self.trades:
            return 0.0
        wins = sum(1 for trade in self.trades if trade.pnl_usd - trade.fees_usd > 0)
        return wins / len(self.trades)
