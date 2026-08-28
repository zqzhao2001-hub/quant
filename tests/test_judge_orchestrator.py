from polymarket_judge.judge.orchestrator import JudgeOrchestrator, JudgeRoutingConfig
from polymarket_judge.schemas import (
    JudgeVerdict,
    MarketFeatures,
    PolymarketMarket,
    Side,
    SignalAction,
    StrategySignal,
)


class StaticJudge:
    provider = "test"
    model = "static"

    def __init__(self, action: SignalAction, confidence: float = 0.9) -> None:
        self.action = action
        self.confidence = confidence

    def judge(self, signal: StrategySignal, features: MarketFeatures) -> JudgeVerdict:
        return JudgeVerdict(
            judge_name="static",
            provider=self.provider,
            model=self.model,
            action=self.action,
            confidence=self.confidence,
            edge=signal.expected_edge,
            rationale="static verdict",
        )


def test_orchestrator_escalates_large_notional_and_accepts_unanimous_trade() -> None:
    features = _features()
    signal = _signal(notional_usd=500, confidence=0.9)
    orchestrator = JudgeOrchestrator(
        cheap_judge=StaticJudge(SignalAction.BUY),
        strong_judge=StaticJudge(SignalAction.BUY),
        config=JudgeRoutingConfig(min_trade_confidence=0.6),
    )

    verdict = orchestrator.evaluate(signal, features)

    assert verdict.used_strong_judge is True
    assert verdict.final_action == SignalAction.BUY
    assert verdict.should_trade is True


def test_orchestrator_blocks_low_liquidity_before_llm_calls() -> None:
    features = _features(liquidity_usd=100)
    signal = _signal()
    orchestrator = JudgeOrchestrator(config=JudgeRoutingConfig(min_trade_confidence=0.6))

    verdict = orchestrator.evaluate(signal, features)

    assert verdict.final_action == SignalAction.HOLD
    assert verdict.should_trade is False
    assert verdict.verdicts[0].judge_name == "rule_prefilter"


def _features(liquidity_usd: float = 10_000) -> MarketFeatures:
    return MarketFeatures(
        market=PolymarketMarket(
            market_id="m1",
            question="Will test pass?",
            liquidity_usd=liquidity_usd,
            outcomes=["Yes", "No"],
        ),
        mid_price=0.45,
        spread=0.02,
        liquidity_usd=liquidity_usd,
    )


def _signal(notional_usd: float = 100, confidence: float = 0.9) -> StrategySignal:
    return StrategySignal(
        strategy_name="test",
        market_id="m1",
        side=Side.YES,
        action=SignalAction.BUY,
        fair_probability=0.55,
        market_probability=0.45,
        expected_edge=0.10,
        notional_usd=notional_usd,
        confidence=confidence,
        thesis="test signal",
    )
