from polymarket_judge.data.polymarket.client import parse_market, parse_order_book
from polymarket_judge.schemas import MarketStatus


def test_parse_market_normalizes_gamma_payload() -> None:
    market = parse_market(
        {
            "conditionId": "0xabc",
            "question": "Will BTC close above 100k?",
            "active": True,
            "outcomes": '["Yes", "No"]',
            "liquidityNum": "12345.67",
            "volumeNum": "999",
            "endDate": "2026-12-31T00:00:00Z",
        }
    )

    assert market.market_id == "0xabc"
    assert market.status == MarketStatus.ACTIVE
    assert market.outcomes == ["Yes", "No"]
    assert market.liquidity_usd == 12345.67


def test_parse_order_book_computes_best_prices_and_spread() -> None:
    book = parse_order_book(
        {
            "bids": [{"price": "0.51", "size": "100"}, {"price": "0.50", "size": "50"}],
            "asks": [{"price": "0.54", "size": "90"}, {"price": "0.55", "size": "80"}],
        },
        market_id="m1",
        token_id="t1",
    )

    assert book.best_bid == 0.51
    assert book.best_ask == 0.54
    assert book.spread == 0.030000000000000027
