import json

import httpx

from quant_judge.judge.grok import GrokJudge
from quant_judge.judge.schemas import JudgeAction, JudgeRequest, SignalSide, StrategySignal


def test_grok_judge_parses_structured_verdict() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "grok-4.6"
        assert body["messages"][0]["role"] == "system"

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "action": "hold",
                                    "confidence": 0.62,
                                    "edge_estimate": 0.04,
                                    "max_position_usd": None,
                                    "risk_flags": [],
                                    "rationale": "Signal needs more confirmation.",
                                    "model": "grok-4.6",
                                    "metadata": {"test": True},
                                }
                            )
                        }
                    }
                ]
            },
        )

    judge = GrokJudge(
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    request = JudgeRequest(
        signal=StrategySignal(
            market_id="m1",
            question="Will event happen?",
            side=SignalSide.YES,
            market_price=0.44,
            probability_estimate=0.50,
        )
    )

    verdict = judge.judge(request)

    assert verdict.action == JudgeAction.HOLD
    assert verdict.confidence == 0.62
    assert verdict.model == "xai:grok-4.6"
