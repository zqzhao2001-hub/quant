from __future__ import annotations

from datetime import datetime, timezone

from polymarket_judge.schemas import MarketFeatures, OrderBookSnapshot, PolymarketMarket


def build_market_features(
    market: PolymarketMarket,
    order_book: OrderBookSnapshot | None = None,
    *,
    news_summary: str | None = None,
) -> MarketFeatures:
    mid_price = None
    spread = None
    if order_book and order_book.best_bid is not None and order_book.best_ask is not None:
        mid_price = (order_book.best_bid + order_book.best_ask) / 2
        spread = order_book.spread

    days_to_resolution = None
    if market.end_date:
        delta = market.end_date - datetime.now(timezone.utc)
        days_to_resolution = delta.total_seconds() / 86_400

    return MarketFeatures(
        market=market,
        mid_price=mid_price,
        spread=spread,
        liquidity_usd=market.liquidity_usd,
        days_to_resolution=days_to_resolution,
        news_summary=news_summary,
    )
