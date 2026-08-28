from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import httpx

from polymarket_judge.schemas import (
    MarketStatus,
    OrderBookLevel,
    OrderBookSnapshot,
    PolymarketMarket,
)


class PolymarketClient:
    """Read-only client for Polymarket Gamma and CLOB APIs."""

    def __init__(
        self,
        gamma_base_url: str | None = None,
        clob_base_url: str | None = None,
        timeout_seconds: float = 20.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.gamma_base_url = (
            gamma_base_url
            or os.getenv("POLYMARKET_GAMMA_BASE_URL")
            or "https://gamma-api.polymarket.com"
        ).rstrip("/")
        self.clob_base_url = (
            clob_base_url
            or os.getenv("POLYMARKET_CLOB_BASE_URL")
            or "https://clob.polymarket.com"
        ).rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout_seconds)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> PolymarketClient:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def list_markets(
        self,
        *,
        active: bool | None = True,
        closed: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PolymarketMarket]:
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if active is not None:
            params["active"] = str(active).lower()
        if closed is not None:
            params["closed"] = str(closed).lower()

        response = self._client.get(f"{self.gamma_base_url}/markets", params=params)
        response.raise_for_status()
        payload = response.json()
        rows = payload if isinstance(payload, list) else payload.get("markets", [])
        return [parse_market(row) for row in rows]

    def get_market(self, market_id_or_slug: str) -> PolymarketMarket:
        response = self._client.get(f"{self.gamma_base_url}/markets/{market_id_or_slug}")
        response.raise_for_status()
        return parse_market(response.json())

    def get_order_book(
        self,
        token_id: str,
        *,
        market_id: str | None = None,
    ) -> OrderBookSnapshot:
        response = self._client.get(f"{self.clob_base_url}/book", params={"token_id": token_id})
        response.raise_for_status()
        return parse_order_book(response.json(), market_id=market_id or token_id, token_id=token_id)


def parse_market(raw: dict[str, Any]) -> PolymarketMarket:
    market_id = str(raw.get("conditionId") or raw.get("id") or raw.get("marketId") or "")
    status = _parse_status(raw)
    outcomes = _parse_jsonish_list(raw.get("outcomes") or raw.get("tokens") or [])

    return PolymarketMarket(
        market_id=market_id,
        question=str(raw.get("question") or raw.get("title") or ""),
        slug=raw.get("slug"),
        url=raw.get("url"),
        status=status,
        outcomes=[str(outcome) for outcome in outcomes],
        liquidity_usd=_parse_float(raw.get("liquidity") or raw.get("liquidityNum") or 0),
        volume_usd=_parse_float(raw.get("volume") or raw.get("volumeNum") or 0),
        end_date=_parse_datetime(raw.get("endDate") or raw.get("end_date_iso")),
        resolved_outcome=raw.get("outcome") or raw.get("resolvedOutcome"),
        raw=raw,
    )


def parse_order_book(
    raw: dict[str, Any],
    *,
    market_id: str,
    token_id: str | None = None,
) -> OrderBookSnapshot:
    return OrderBookSnapshot(
        market_id=market_id,
        token_id=token_id,
        bids=[_parse_level(level) for level in raw.get("bids", [])],
        asks=[_parse_level(level) for level in raw.get("asks", [])],
    )


def _parse_status(raw: dict[str, Any]) -> MarketStatus:
    if raw.get("resolved") or raw.get("archived"):
        return MarketStatus.RESOLVED
    if raw.get("closed"):
        return MarketStatus.CLOSED
    if raw.get("active"):
        return MarketStatus.ACTIVE
    return MarketStatus.UNKNOWN


def _parse_level(raw: dict[str, Any]) -> OrderBookLevel:
    return OrderBookLevel(price=_parse_float(raw.get("price")), size=_parse_float(raw.get("size")))


def _parse_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0
    return float(value)


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        normalized = value.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized).astimezone(timezone.utc)
    return None


def _parse_jsonish_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return [value]
        return parsed if isinstance(parsed, list) else [parsed]
    return [value]
