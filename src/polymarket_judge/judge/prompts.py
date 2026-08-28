from __future__ import annotations

from polymarket_judge.schemas import MarketFeatures, StrategySignal


SYSTEM_PROMPT = """You are a conservative Polymarket trading judge.
Return only structured JSON with action, confidence, edge, risk_flags, and rationale.
Prefer HOLD or SKIP when data is missing, liquidity is weak, or the market resolution is ambiguous.
"""


def build_judge_prompt(signal: StrategySignal, features: MarketFeatures) -> str:
    market = features.market
    return f"""
Market:
- id: {market.market_id}
- question: {market.question}
- status: {market.status}
- outcomes: {market.outcomes}
- liquidity_usd: {features.liquidity_usd}
- mid_price: {features.mid_price}
- spread: {features.spread}
- days_to_resolution: {features.days_to_resolution}
- news_summary: {features.news_summary or "N/A"}

Strategy signal:
- strategy_name: {signal.strategy_name}
- side: {signal.side}
- action: {signal.action}
- fair_probability: {signal.fair_probability}
- market_probability: {signal.market_probability}
- expected_edge: {signal.expected_edge}
- notional_usd: {signal.notional_usd}
- confidence: {signal.confidence}
- thesis: {signal.thesis}

Judge whether this signal is safe enough to trade. Return JSON only.
""".strip()
