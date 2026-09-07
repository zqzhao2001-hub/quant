import pytest

from quant_judge.judge.router import EnsembleJudge, PrefilterConfig, RuleBasedPrefilter
from quant_judge.judge.schemas import (
    JudgeAction,
    JudgeRequest,
    JudgeVerdict,
    RiskFlag,
    SignalSide,
    StrategySignal,
)


class StaticJudge:
    def __init__(self, verdict: JudgeVerdict) -> None:
        self.name = verdict.model
        self._verdict = verdict

    def judge(self, request: JudgeRequest) -> JudgeVerdict:
        return self._verdict


def test_strategy_signal_signed_edge_for_yes() -> None:
    signal = StrategySignal(
        market_id="m1",
        question="Will event happen?",
        side=SignalSide.YES,
        market_price=0.42,
        probability_estimate=0.55,
    )

    assert signal.signed_edge == pytest.approx(0.13)


def test_prefilter_rejects_small_edge() -> None:
    request = JudgeRequest(
        signal=StrategySignal(
            market_id="m1",
            question="Will event happen?",
            side=SignalSide.YES,
            market_price=0.50,
            probability_estimate=0.51,
        )
    )

    verdict = RuleBasedPrefilter(PrefilterConfig(min_absolute_edge=0.03)).judge(request)

    assert verdict is not None
    assert verdict.action == JudgeAction.SKIP
    assert RiskFlag.EDGE_TOO_SMALL in verdict.risk_flags


def test_ensemble_holds_on_model_disagreement() -> None:
    request = JudgeRequest(
        signal=StrategySignal(
            market_id="m1",
            question="Will event happen?",
            side=SignalSide.YES,
            market_price=0.40,
            probability_estimate=0.55,
        )
    )
    ensemble = EnsembleJudge(
        models=[
            StaticJudge(
                JudgeVerdict(
                    action=JudgeAction.BUY_YES,
                    confidence=0.7,
                    max_position_usd=10,
                    rationale="Positive edge.",
                    model="cheap",
                )
            ),
            StaticJudge(
                JudgeVerdict(
                    action=JudgeAction.HOLD,
                    confidence=0.6,
                    rationale="Insufficient evidence.",
                    model="strong",
                )
            ),
        ],
        prefilter=RuleBasedPrefilter(PrefilterConfig(min_absolute_edge=0.03)),
    )

    verdict = ensemble.judge(request)

    assert verdict.action == JudgeAction.HOLD
    assert RiskFlag.MODEL_DISAGREEMENT in verdict.risk_flags
    assert verdict.model == "ensemble"
