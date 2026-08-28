import json

import httpx

from polymarket_judge.judge.factory import build_judge_client
from polymarket_judge.judge.llm_clients import HeuristicJudgeClient, OpenAICompatibleJudgeClient
from polymarket_judge.schemas import (
    MarketFeatures,
    PolymarketMarket,
    Side,
    SignalAction,
    StrategySignal,
)


def test_xai_provider_builds_openai_compatible_client(monkeypatch) -> None:
    monkeypatch.setenv("XAI_API_KEY", "test-key")

    client = build_judge_client(
        "strong",
        {"provider": "xai", "model": "grok-4", "api_key_env": "XAI_API_KEY"},
    )

    assert isinstance(client, OpenAICompatibleJudgeClient)
    assert client.provider == "xai"
    assert client.model == "grok-4"
    assert client.base_url == "https://api.x.ai/v1"


def test_xai_provider_falls_back_without_api_key(monkeypatch) -> None:
    monkeypatch.delenv("XAI_API_KEY", raising=False)

    client = build_judge_client(
        "strong",
        {"provider": "xai", "model": "grok-4", "api_key_env": "XAI_API_KEY"},
    )

    assert isinstance(client, HeuristicJudgeClient)
    assert client.model == "strong-xai-missing-key"


def test_openai_compatible_client_parses_grok_verdict() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.x.ai/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-key"
        body = json.loads(request.content)
        assert body["model"] == "grok-4"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "action": "BUY",
                                    "confidence": 0.82,
                                    "edge": 0.07,
                                    "risk_flags": [],
                                    "rationale": "Grok accepts the signal.",
                                }
                            )
                        }
                    }
                ]
            },
        )

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = OpenAICompatibleJudgeClient(
        provider="xai",
        model="grok-4",
        api_key="test-key",
        base_url="https://api.x.ai/v1",
        client=http_client,
    )

    verdict = client.judge(_signal(), _features())

    assert verdict.provider == "xai"
    assert verdict.model == "grok-4"
    assert verdict.action == SignalAction.BUY
    assert verdict.confidence == 0.82
    assert verdict.rationale == "Grok accepts the signal."


def _features() -> MarketFeatures:
    return MarketFeatures(
        market=PolymarketMarket(
            market_id="m1",
            question="Will Grok integration work?",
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
