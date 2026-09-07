from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class SignalSide(StrEnum):
    YES = "yes"
    NO = "no"


class JudgeAction(StrEnum):
    BUY_YES = "buy_yes"
    BUY_NO = "buy_no"
    HOLD = "hold"
    SKIP = "skip"


class RiskFlag(StrEnum):
    LOW_LIQUIDITY = "low_liquidity"
    WIDE_SPREAD = "wide_spread"
    AMBIGUOUS_RESOLUTION = "ambiguous_resolution"
    NEWS_DEPENDENT = "news_dependent"
    MODEL_DISAGREEMENT = "model_disagreement"
    PRICE_OUT_OF_RANGE = "price_out_of_range"
    EDGE_TOO_SMALL = "edge_too_small"


class StrategySignal(BaseModel):
    market_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    side: SignalSide
    market_price: float = Field(ge=0, le=1)
    probability_estimate: float = Field(ge=0, le=1)
    liquidity_usd: float | None = Field(default=None, ge=0)
    spread: float | None = Field(default=None, ge=0, le=1)
    thesis: str = Field(default="", description="Human-readable reason produced by the strategy.")
    evidence: list[str] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def signed_edge(self) -> float:
        if self.side == SignalSide.YES:
            return self.probability_estimate - self.market_price
        return (1 - self.probability_estimate) - self.market_price


class JudgeRequest(BaseModel):
    signal: StrategySignal
    context: dict[str, Any] = Field(default_factory=dict)


class JudgeVerdict(BaseModel):
    action: JudgeAction
    confidence: float = Field(ge=0, le=1)
    edge_estimate: float | None = None
    max_position_usd: float | None = Field(default=None, ge=0)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    rationale: str = Field(min_length=1)
    model: str = Field(default="rules")
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("risk_flags")
    @classmethod
    def dedupe_risk_flags(cls, flags: list[RiskFlag]) -> list[RiskFlag]:
        return list(dict.fromkeys(flags))

    @model_validator(mode="after")
    def require_position_for_trade(self) -> JudgeVerdict:
        if self.action in {JudgeAction.BUY_YES, JudgeAction.BUY_NO} and not self.max_position_usd:
            raise ValueError("trade verdicts must include max_position_usd")
        return self
